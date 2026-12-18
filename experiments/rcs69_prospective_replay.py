"""Rejeu prospectif CPU, corpus C3 immuable; aucune validation médicale."""
import hashlib
import json
from pathlib import Path
import platform
import numpy as np
from experiments.rcs69_diffusion_numpy import D, Denoiser, synthetic_signals, mad_scores, metrics

ROOT = Path(__file__).resolve().parents[1]
FROZEN = "67ac71b4e6806a83e0bd150f1adf1141fc2453fb1bfda58fbdd77373eb711772"
SEEDS = (42, 43, 44)
BUDGETS = (20, 250)

def run():
    data = (ROOT / "planning/rcs69_prospective_candidate.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != FROZEN:
        raise ValueError("Corpus différent du gel prospectif")
    cases = json.loads(data)["cases"]
    binary = [c for c in cases if c["label"] is not None]
    x = np.asarray([c["signal"] for c in binary])
    y = np.asarray([c["label"] for c in binary])
    if len(cases) != 10 or len(binary) != 7 or x.shape != (7, D) or not np.isfinite(x).all():
        raise ValueError("Contrat des cas invalide")
    results = []
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        train = synthetic_signals(rng, 320)
        valid = synthetic_signals(rng, 96)
        base = metrics(y, mad_scores(train, x), float(np.quantile(mad_scores(train, valid), .95)))
        for updates in BUDGETS:
            model = Denoiser(seed + 1)
            losses = model.train(train, np.random.default_rng(seed + 2), updates=updates)
            threshold = float(np.quantile(model.scores(np.random.default_rng(seed + 3), valid), .95))
            scores = model.scores(np.random.default_rng(seed + 4), x)
            results.append({"seed": seed, "updates": updates, "loss_end": float(losses[-1]),
                            "baseline": base, "diffusion": metrics(y, scores, threshold),
                            "train_sha256": hashlib.sha256(train.tobytes()).hexdigest(),
                            "validation_sha256": hashlib.sha256(valid.tobytes()).hexdigest()})
    improved = all(results[i+1]["diffusion"]["recall"] > results[i]["diffusion"]["recall"]
                   and results[i+1]["diffusion"]["FP"] <= 1 for i in range(0, len(results), 2))
    return {"scope": "synthetic_nonmedical_exploratory", "corpus_sha256": FROZEN,
            "python": platform.python_version(), "numpy": np.__version__, "seeds": SEEDS,
            "budgets": BUDGETS, "n_binary": len(binary), "binary_normals": 4, "binary_anomalies": 3,
            "boundary_cases": [{"case_id": c["case_id"], "status": "ND_not_executed"}
                               for c in cases if c["label"] is None],
            "criterion": "recall_250_gt_recall_20_all_seeds_and_FP_250_le_1",
            "criterion_satisfied": improved, "runs": results,
            "limitations": ["Tiny common fixed test; three seeds do not create independent test cases.",
                            "Boundary cases not evaluated; no clinical, cost, energy or live LLM claims."]}

if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2, allow_nan=False))
