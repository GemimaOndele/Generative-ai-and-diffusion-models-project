"""RCS-71 — DDPM, baselines et règle de seuil (données jouets, sans téléchargement)."""
import sys
from pathlib import Path

import unittest
try:
    import pytest
except ModuleNotFoundError as exc:
    if exc.name != 'pytest':
        raise
    raise unittest.SkipTest('Suite RCS-71 exécutée par sa CI dédiée') from exc
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rcs.j1.diffusion import DDPMConfig, TabularDDPM  # noqa: E402
from rcs.j1.evaluate import evaluate, threshold_at_fpr  # noqa: E402



def _toy(n=600, seed=0):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(n, 5))
    cond = np.eye(3)[rng.integers(0, 3, n)]
    return np.hstack([x, cond])


def test_mode_recall_uses_only_positive_failures_in_denominator():
    scores = np.array([0.9, 0.1, 0.99, 0.01])
    labels = np.array([1, 1, 0, 0])
    modes = pd.DataFrame({"TWF": [1, 1, 1, 0]})
    result = evaluate(scores, labels, 0.5, modes)
    assert result["recall_TWF"] == 0.5
    assert result["n_TWF"] == 2


def test_ddpm_trains_scores_and_samples_deterministically():
    x = _toy()
    m = TabularDDPM(DDPMConfig(train_steps=450, seed=0)).fit(x)
    s1 = m.score_denoising_mse(x[:50], seed=1)
    s2 = m.score_denoising_mse(x[:50], seed=1)
    assert s1.shape == (50,) and np.allclose(s1, s2)
    assert m.score(x[:20], t0=10, k=2, nfe=3).shape == (20,)
    assert m.sample(x[:10, 5:]).shape == (10, 5)
    assert m.loss_history[0] > m.loss_history[-1]


def test_ddpm_flags_obvious_outliers():
    x = _toy(1500)
    m = TabularDDPM(DDPMConfig(train_steps=800, seed=0)).fit(x)
    out = x[:50].copy()
    out[:, :5] += 6.0
    assert m.score_denoising_mse(out).mean() > m.score_denoising_mse(x[:50]).mean()


def test_threshold_is_computed_on_validation_normals_only():
    s = np.r_[np.arange(100), 1000.0]
    y = np.r_[np.zeros(100), 1]
    thr = threshold_at_fpr(s, y, 0.05)
    assert thr < 100
    m = evaluate(np.array([0.0, 200.0]), np.array([0, 1]), thr)
    assert m["recall_at_thr"] == 1.0 and m["fpr_test_at_thr"] == 0.0


def test_results_csv_common_schema_and_ten_cases():
    import csv
    p = Path(__file__).resolve().parents[1] / "experiments" / "results" / "j1_cases_results.csv"
    with open(p, encoding="utf-8") as f:
        r = list(csv.DictReader(f))
    assert list(r[0].keys()) == ["case_id", "strategy", "metric", "value", "unit", "evidence_status", "notes"]
    assert len({x["case_id"] for x in r}) == 10
    assert {x["evidence_status"] for x in r} == {"mesuré"}
    assert {"B0a_zscore", "G1-A_ddpm_denoising_mse_nt10"} <= {x["strategy"] for x in r}


def test_historical_case_inventory_is_not_a_freeze_claim():
    import json
    p = Path(__file__).resolve().parents[1] / "experiments" / "j1_diffusion"
    manifest = json.loads((p / "case_inventory.json").read_text(encoding="utf-8"))
    cases = [json.loads(line) for line in (p / "test_cases.jsonl").read_text(encoding="utf-8").splitlines()]
    assert manifest["freeze_commit"] is None and not manifest["pre_evaluation_freeze_verified"]
    assert len({case["udi"] for case in cases}) == 10
    assert [(c["id"], c["udi"], c["label"]) for c in manifest["cases"]] == [(c["id"], c["udi"], c["label"]) for c in cases]


def test_case_selection_rule_does_not_use_model_scores():
    """La règle de sélection des 10 cas ne dépend que des données, du split et des labels (pas des scores)."""
    import ast
    root = Path(__file__).resolve().parents[1]
    src = (root / "src" / "run_j1_cases.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "frozen_cases")
    assert [a.arg for a in fn.args.args] == ["df", "i_test"]
    names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
    assert not names & {"scores", "score", "model", "thr", "threshold", "results"}


def test_reproduction_report_matches_committed_cases():
    import hashlib
    import json
    root = Path(__file__).resolve().parents[1]
    rep = json.loads((root / "experiments" / "results" / "j1_reproduction_2026-11-24.json").read_text(encoding="utf-8"))
    raw = (root / "experiments" / "j1_diffusion" / "test_cases.jsonl").read_bytes()
    case_sha = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()  # LF normalisé (Windows/Linux)
    assert rep["case_file_sha256"] == case_sha
    assert rep["max_abs_difference_quality_metrics"] == 0


def test_cases_and_protocol_share_scoring_seeds_and_thresholds():
    """Les 10 cas et le protocole 3 seeds utilisent les mêmes graines de scoring, donc les mêmes seuils."""
    import importlib.util
    root = Path(__file__).resolve().parents[1]
    from rcs.j1 import protocol

    assert protocol.scoring_seeds(0) == (100, 200)
    for script in ("run_j1_cases.py", "run_j1_diffusion.py"):
        src = (root / "src" / script).read_text(encoding="utf-8")
        assert "from rcs.j1.protocol import" in src and "seed=101" not in src, script

    spec = importlib.util.spec_from_file_location("run_j1_cases", root / "src" / "run_j1_cases.py")
    cases = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cases)

    x = _toy(800)
    y = np.zeros(len(x), dtype=int)
    ddpm = TabularDDPM(DDPMConfig(train_steps=200, seed=0)).fit(x)
    fn_val, _ = cases.case_models(x, ddpm=ddpm)["G1-A_ddpm_denoising_mse_nt10"]
    thr_cases = threshold_at_fpr(fn_val(x[:200]), y[:200])
    thr_protocol = protocol.diffusion_threshold(ddpm, x[:200], y[:200], 0, dict(method="denoising_mse", n_t=10, k=4))
    assert thr_cases == thr_protocol


def test_config_records_effective_ddpm_config_per_seed():
    import json
    res = Path(__file__).resolve().parents[1] / "experiments" / "results"
    cfg = json.loads((res / "j1_config.json").read_text(encoding="utf-8"))
    assert sorted(cfg["ddpm_per_seed"]) == [str(s) for s in cfg["seeds"]]
    assert all(c["seed"] == int(s) for s, c in cfg["ddpm_per_seed"].items())
    runs = [json.loads(l) for l in (res / "j1_runs.jsonl").read_text(encoding="utf-8").splitlines()]
    ddpm_runs = [r for r in runs if r["model"].startswith("G1-")]
    assert ddpm_runs and all(r["ddpm_config"]["seed"] == r["seed"] for r in ddpm_runs)
    assert all(r["scoring_seeds"] == {"val": r["seed"] + 100, "test": r["seed"] + 200} for r in ddpm_runs)


def test_copy_indicator_is_descriptive_only():
    import json
    root = Path(__file__).resolve().parents[1]
    gen = (root / "experiments" / "results" / "j1_generation.json").read_text(encoding="utf-8")
    doc = (root / "docs" / "32_rcs71_baseline_vs_diffusion.md").read_text(encoding="utf-8")
    assert "DESCRIPTIF" in gen and "aucun signal de copie" not in doc
    assert "double le rappel" not in doc


def test_ci_reproduces_full_benchmark_and_ten_cases():
    """La CI de la PR doit régénérer les résultats, pas seulement tester des données jouets."""
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "rcs71-j1.yml").read_text(encoding="utf-8")
    for required in (
        "python scripts/download_ai4i.py",
        "python src/run_j1_diffusion.py",
        "python src/run_j1_cases.py",
        "actions/upload-artifact@v4",
        "experiments/results/j1_cases_results.csv",
    ):
        assert required in workflow
