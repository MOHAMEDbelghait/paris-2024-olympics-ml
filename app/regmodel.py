"""Interactive country medal regression (Task 13.16.5).

Loads the two persisted Random-Forest regressors from notebook 11 and serves
single-NOC inference for the dashboard's Country Medal Regression tab.

- Features are the exact seven notebook-08 delegation aggregates, computed
  from the already-cached athletes/medals_total tables — nothing is invented
  or silently imputed.
- The log1p variant is fit on log1p(Total); predictions are back-transformed
  with expm1 exactly as in training.
- medal counts cannot be negative: a negative raw estimate is returned AND
  flagged (``negative_raw=True``); callers must show the raw value, not hide it.
"""
import json
from pathlib import Path

import joblib
import numpy as np

from . import data

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "models"
META_PATH = MODELS_DIR / "country_regressor_metadata.json"

FEATURE_COLS = ["n_athletes", "n_female", "n_male", "pct_female",
                "mean_age", "n_disciplines", "n_events"]

VARIANTS = {
    "plain": {"label": "Random Forest", "file": "country_regressor_plain.joblib",
              "log_target": False},
    "log1p": {"label": "Random Forest — log1p target",
              "file": "country_regressor_log1p.joblib", "log_target": True},
}

_cache = {}
_meta = None
_country_index = None  # noc -> dict(name, actual_total, features)


def metadata():
    global _meta
    if _meta is None:
        _meta = json.loads(META_PATH.read_text())
    return _meta


def load_model(variant="plain"):
    """Lazy-load a regressor; cached per variant for the process lifetime."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}")
    fname = VARIANTS[variant]["file"]
    if fname not in _cache:
        _cache[fname] = joblib.load(MODELS_DIR / fname)
    return _cache[fname]


def _n_unique_json(series):
    """Distinct items across JSON-encoded list strings (nb08 logic)."""
    seen = set()
    for s in series.dropna():
        try:
            seen.update(json.loads(s))
        except Exception:
            pass
    return len(seen)


def _build_country_index():
    """noc -> {name, actual_total, features} for all participating NOCs.

    Reproduces notebook 08's per-NOC aggregation exactly, computed once.
    """
    global _country_index
    if _country_index is not None:
        return _country_index
    ath = data.athletes()
    mt = data.medals_total()
    totals = mt.set_index("country_code")["Total"]
    mt_names = (mt.set_index("country_code")["country_long"]
                .combine_first(mt.set_index("country_code")["country"]))
    ath_names = (ath.drop_duplicates("country_code").set_index("country_code")
                 ["country_long"].combine_first(
                     ath.drop_duplicates("country_code")
                     .set_index("country_code")["country"]))

    idx = {}
    for noc, g in ath.groupby("country_code"):
        n = len(g)
        n_female = int((g["gender"] == "Female").sum())
        n_male = int((g["gender"] == "Male").sum())
        feats = {
            "n_athletes": float(n),
            "n_female": float(n_female),
            "n_male": float(n_male),
            "pct_female": n_female / n if n else np.nan,
            "mean_age": float(g["age_years"].mean()),
            "n_disciplines": float(_n_unique_json(g["disciplines"])),
            "n_events": float(_n_unique_json(g["events"])),
        }
        actual = float(totals.get(noc, 0.0))
        name = mt_names.get(noc) or ath_names.get(noc) or noc
        idx[noc] = {"name": name, "actual_total": actual, "features": feats}
    _country_index = idx
    return idx


def country_options():
    """[(label, noc)] sorted by name, for the dashboard dropdown."""
    idx = _build_country_index()
    return sorted(((f"{v['name']} ({k}) — {int(v['actual_total'])} medals", k)
                   for k, v in idx.items()), key=lambda t: t[0])


def partition_of(noc):
    """'held-out test' | 'training' | 'unknown' for a NOC code."""
    sp = metadata()["split"]
    if noc in sp["test_country_codes"]:
        return "held-out test"
    if noc in sp["train_country_codes"]:
        return "training"
    return "unknown"


class RegressionInputError(ValueError):
    """Expected, user-safe validation failure (unknown NOC, insufficient
    delegation features). Only these messages may be shown in the UI."""


def predict(noc, variant="plain"):
    """Real model inference for one NOC.

    Returns dict with raw + display estimates, actual total, the exact
    feature vector used, partition label, and model metrics — or raises
    RegressionInputError for an unknown NOC / insufficient features.
    """
    idx = _build_country_index()
    if noc not in idx:
        raise RegressionInputError(f"Unknown NOC code: {noc!r}")
    entry = idx[noc]
    feats = entry["features"]
    vec = np.array([[feats[c] for c in FEATURE_COLS]], dtype=float)
    if not np.isfinite(vec).all():
        raise RegressionInputError(
            f"Insufficient delegation data for {entry['name']} "
            f"(non-finite feature values); cannot produce an estimate.")

    model = load_model(variant)
    raw = float(model.predict(vec)[0])
    if VARIANTS[variant]["log_target"]:
        raw = float(np.expm1(raw))

    meta = metadata()["models"][variant]
    return {
        "noc": noc,
        "country": entry["name"],
        "variant": variant,
        "variant_label": VARIANTS[variant]["label"],
        "raw_estimate": raw,
        "estimate": max(raw, 0.0),          # medal counts can't be negative
        "negative_raw": raw < 0,
        "actual_total": entry["actual_total"],
        "difference": max(raw, 0.0) - entry["actual_total"],
        "features": feats,
        "partition": partition_of(noc),
        "test_r2": meta["test_metrics"]["R2"],
        "cv_r2": meta["cv_metrics"]["cv_r2_original_scale"],
    }
