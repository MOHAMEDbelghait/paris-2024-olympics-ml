"""Trained medal-prediction models: loading, prediction, explainability.

Artifacts are read-only joblib pipelines from models/ (Task 9). Nothing here
trains or modifies them. Feature engineering replicates notebooks/02 + /05:
flags are derived from raw inputs exactly as in ml_dataset.parquet.
"""
import json
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"

FEATURES_A = ["age_years", "height", "gender", "country_code",
              "primary_discipline", "function", "height_missing", "age_outlier",
              "n_events", "n_events_missing"]
FEATURES_B = [f for f in FEATURES_A if f != "country_code"]

MODELS = {
    "a": {
        "label": "Model A — Random Forest (known-country)",
        "file": "random_forest_known_country.joblib",
        "features": FEATURES_A,
        "threshold": 0.40,
        "uses_country": True,
    },
    "b": {
        "label": "Model B — Logistic Regression (country-independent)",
        "file": "logistic_regression_unseen_country.joblib",
        "features": FEATURES_B,
        "threshold": 0.50,
        "uses_country": False,
    },
}

# Model A artifact selection (Task 13.16.2). The 200-tree original remains
# the default and rollback artifact; the compact 100-tree variant is opt-in
# via the MODEL_A_VARIANT environment variable ("compact"/"100"/"rf100").
MODEL_A_FILE_ORIGINAL = "random_forest_known_country.joblib"
MODEL_A_FILE_COMPACT = "random_forest_known_country_100_trees.joblib"


def _model_a_file():
    v = os.environ.get("MODEL_A_VARIANT", "").strip().lower()
    if v in ("compact", "100", "rf100"):
        return MODEL_A_FILE_COMPACT
    return MODEL_A_FILE_ORIGINAL


def _artifact_file(key):
    if key == "a":
        return _model_a_file()
    return MODELS[key]["file"]


_cache = {}
_meta = None


def metadata():
    global _meta
    if _meta is None:
        _meta = json.loads((MODELS_DIR / "model_metadata.json").read_text())
    return _meta


def load_model(key):
    """Lazy-load a pipeline; cached for the process lifetime.

    Cache is keyed by resolved artifact filename, so switching MODEL_A_VARIANT
    at runtime can never return the wrong model — both variants may coexist.
    """
    fname = _artifact_file(key)
    if fname not in _cache:
        _cache[fname] = joblib.load(MODELS_DIR / fname)
    return _cache[fname]


def category_options():
    """Valid categories from ml_dataset.parquet (the training population)."""
    df = pd.read_parquet(ROOT / "data" / "processed" / "ml_dataset.parquet",
                         columns=["gender", "country_code", "primary_discipline",
                                  "function"])
    return {
        "gender": sorted(df["gender"].dropna().unique().tolist()),
        "country_code": sorted(df["country_code"].dropna().unique().tolist()),
        "primary_discipline": sorted(df["primary_discipline"].dropna().unique().tolist()),
        "function": sorted(df["function"].dropna().unique().tolist()),
    }


def _to_float(v):
    """Gradio Number may return None/'' for empty input."""
    if v is None or v == "":
        return np.nan
    try:
        return float(v)
    except (TypeError, ValueError):
        return np.nan


def build_features(age, height, gender, country_code, discipline, function,
                   n_events):
    """Raw form inputs -> feature row replicating ml_dataset engineering.

    Returns (DataFrame with both feature sets' columns, error_or_None).
    """
    age = _to_float(age)
    if np.isnan(age):
        return None, "Age is required (number of years)."
    if not (5 <= age <= 100):
        return None, "Age must be between 5 and 100 years."

    height = _to_float(height)
    if not np.isnan(height) and not (100 <= height <= 230):
        return None, "Height must be between 100 and 230 cm, or left empty."

    n_events = _to_float(n_events)
    if not np.isnan(n_events):
        if not n_events.is_integer() or not (1 <= n_events <= 15):
            return None, "Number of events must be a whole number (1–15), or left empty."
        n_events = int(n_events)

    if not gender:
        return None, "Gender is required."
    if not discipline:
        return None, "Primary discipline is required."
    if not function:
        return None, "Function is required."

    row = {
        "age_years": age,
        "height": height,
        "gender": str(gender),
        "country_code": str(country_code) if country_code else "ZZZ",
        "primary_discipline": str(discipline),
        "function": str(function),
        "height_missing": int(np.isnan(height)),
        "age_outlier": int(age < 15 or age > 50),
        "n_events": n_events,
        "n_events_missing": int(np.isnan(n_events)),
    }
    return pd.DataFrame([row]), None


def predict(key, features_df):
    """Return dict(prob, predicted, threshold, model_label)."""
    spec = MODELS[key]
    cols = spec["features"]
    X = features_df.reindex(columns=cols)
    pipe = load_model(key)
    prob = float(pipe.predict_proba(X)[:, 1][0])
    return {
        "probability": prob,
        "predicted": int(prob >= spec["threshold"]),
        "threshold": spec["threshold"],
        "model_label": spec["label"],
        "uses_country": spec["uses_country"],
    }


def feature_names(pipe):
    """Expanded feature names after the ColumnTransformer."""
    pre = pipe.named_steps["preprocess"]
    return list(pre.get_feature_names_out())


def importance(key):
    """Global feature relevance for charts.

    RandomForest -> impurity-based feature_importances_.
    LogisticRegression -> learned coefficients (signed; positive = medalist).
    Returns (names, values, kind).
    """
    pipe = load_model(key)
    names = feature_names(pipe)
    model = pipe.named_steps["model"]
    if hasattr(model, "feature_importances_"):
        vals = np.asarray(model.feature_importances_, dtype=float)
        order = np.argsort(-vals)
        return ([names[i] for i in order], [float(vals[i]) for i in order],
                "RandomForest impurity importance (global, all training data)")
    coef = np.asarray(model.coef_[0], dtype=float)
    order = np.argsort(-np.abs(coef))
    return ([names[i] for i in order], [float(coef[i]) for i in order],
            "LogisticRegression coefficients (signed; + = higher medalist odds)")
