"""RCS-71 — protocole de scoring J1 commun au run principal et aux 10 cas historiques.

Un seul endroit fixe les graines de scoring : les seuils des 10 cas sont ainsi calculés exactement
comme ceux du protocole à 3 seeds (`src/run_j1_diffusion.py`), et non avec une graine propre.
"""
from __future__ import annotations

import numpy as np

from rcs.j1.evaluate import threshold_at_fpr

VAL_SEED_OFFSET = 100   # graine du bruit de scoring sur la validation (seuil)
TEST_SEED_OFFSET = 200  # graine du bruit de scoring sur le test / les cas


def scoring_seeds(seed: int) -> tuple[int, int]:
    """(graine validation, graine test) pour un seed d'entraînement donné."""
    return seed + VAL_SEED_OFFSET, seed + TEST_SEED_OFFSET


def diffusion_score(ddpm, x, seed, method, **kw):
    if method == "denoising_mse":
        return ddpm.score_denoising_mse(x, seed=seed, **kw)
    return ddpm.score(x, seed=seed, **kw)


def diffusion_val_test_scores(ddpm, x_val, x_test, seed: int, kw: dict) -> tuple[np.ndarray, np.ndarray]:
    """Scores validation et test d'une variante de diffusion, avec les graines du protocole."""
    s_val_seed, s_test_seed = scoring_seeds(seed)
    return diffusion_score(ddpm, x_val, s_val_seed, **kw), diffusion_score(ddpm, x_test, s_test_seed, **kw)


def diffusion_threshold(ddpm, x_val, y_val, seed: int, kw: dict) -> float:
    """Seuil = quantile 95 % des scores normaux de validation, graine de validation du protocole."""
    return threshold_at_fpr(diffusion_score(ddpm, x_val, scoring_seeds(seed)[0], **kw), y_val)
