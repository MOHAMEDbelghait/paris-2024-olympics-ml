"""Saved experiment artifacts for the ML dashboard (Tasks 12.1 / 12.2).

Loads the clustering (notebook 07) and country-regression (notebook 08)
report files ONCE per process. Nothing here trains or refits anything —
the dashboard only displays saved results.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"

CLUSTER_PROFILES = REPORTS / "athlete_cluster_profiles.csv"
CLUSTER_METRICS = REPORTS / "athlete_cluster_metrics.json"
CLUSTER_FIGURES = {
    "pca": FIGURES / "fig_cluster_pca.png",
    "k_selection": FIGURES / "fig_cluster_k_selection.png",
    "sizes": FIGURES / "fig_cluster_sizes.png",
    "silhouette_compare": FIGURES / "fig_cluster_silhouette_compare.png",
}

REG_METRICS = REPORTS / "country_regression_metrics.json"
REG_CV = REPORTS / "country_regression_cv.json"
REG_PREDICTIONS = REPORTS / "country_regression_predictions.csv"
REG_IMPORTANCE = REPORTS / "country_regression_feature_importance.csv"
REG_COEFFICIENTS = REPORTS / "country_regression_coefficients.csv"
REG_FIGURES = {
    "eda": FIGURES / "fig_country_eda.png",
    "top15": FIGURES / "fig_country_top15.png",
    "pred_resid": FIGURES / "fig_country_pred_resid.png",
    "model_compare": FIGURES / "fig_country_model_compare.png",
    "importance": FIGURES / "fig_country_importance.png",
}

_cache = {}


def _load(key, loader):
    if key not in _cache:
        _cache[key] = loader()
    return _cache[key]


def cluster_profiles():
    return _load("cluster_profiles",
                 lambda: pd.read_csv(CLUSTER_PROFILES))


def cluster_metrics():
    return _load("cluster_metrics",
                 lambda: json.loads(CLUSTER_METRICS.read_text()))


def cluster_figure(name):
    """Path to a saved clustering figure, or None if missing."""
    p = CLUSTER_FIGURES.get(name)
    return str(p) if p and p.exists() else None


def regression_metrics():
    return _load("reg_metrics",
                 lambda: json.loads(REG_METRICS.read_text()))


def regression_cv():
    return _load("reg_cv",
                 lambda: json.loads(REG_CV.read_text()))


def regression_predictions():
    return _load("reg_preds",
                 lambda: pd.read_csv(REG_PREDICTIONS))


def regression_importance():
    return _load("reg_imp",
                 lambda: pd.read_csv(REG_IMPORTANCE))


def regression_coefficients():
    return _load("reg_coef",
                 lambda: pd.read_csv(REG_COEFFICIENTS))


def regression_figure(name):
    p = REG_FIGURES.get(name)
    return str(p) if p and p.exists() else None


def missing_report():
    """List of expected artifact paths that do not exist (for tests/UI)."""
    paths = [CLUSTER_PROFILES, CLUSTER_METRICS, *CLUSTER_FIGURES.values(),
             REG_METRICS, REG_CV, REG_PREDICTIONS, REG_IMPORTANCE,
             REG_COEFFICIENTS, *REG_FIGURES.values()]
    return [str(p) for p in paths if not p.exists()]
