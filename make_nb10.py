"""Generate notebooks/10_compact_model_a_finalization.ipynb (Task 13.16.2)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "notebooks" / "10_compact_model_a_finalization.ipynb"

cells = []

def md(src):
    cells.append({"cell_type": "markdown", "metadata": {},
                  "source": src.strip("\n").splitlines(True)})

def code(src):
    cells.append({"cell_type": "code", "metadata": {},
                  "execution_count": None, "outputs": [],
                  "source": src.strip("\n").splitlines(True)})

md("""# 10 — Compact Model A Finalization (100-tree Random Forest)

**Task 13.16.2.** Promote the experimentally validated `rf_100` configuration
from notebook 09 into a production-compatible Model A artifact, so the
dashboard can fit inside Render Free's 512 MB RAM.

- **Identical recipe to notebook 05** — same data, target, features
  (Set B, 10 incl. `country_code`), preprocessing, stratified 80/20 split
  (`random_state=42`), OOF 5-fold threshold selection, GroupKFold-by-NOC
  evaluation. Only `n_estimators` changes: 200 → **100**.
- The original `models/random_forest_known_country.joblib` (200 trees) is
  **never modified** — it remains the rollback artifact.
- New artifact: `models/random_forest_known_country_100_trees.joblib`
  (Git LFS, same as the original).
- New metadata: `models/model_metadata_100_trees.json` — same schema as
  `model_metadata.json`, single-model entry.""")

code("""import json
import platform
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import psutil
import sklearn

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (accuracy_score, average_precision_score,
                             f1_score, precision_score, recall_score,
                             roc_auc_score)
from sklearn.model_selection import (GroupKFold, StratifiedKFold,
                                     cross_val_predict, train_test_split)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

RANDOM_STATE = 42
TEST_SIZE = 0.2
N_ESTIMATORS = 100  # <-- the only change vs the shipped Model A

ROOT = Path.cwd()
if not (ROOT / "data" / "processed").exists():
    ROOT = ROOT.parent
PROCESSED = ROOT / "data" / "processed"
MODELS_DIR = ROOT / "models"
ARTIFACT = MODELS_DIR / "random_forest_known_country_100_trees.joblib"
META_PATH = MODELS_DIR / "model_metadata_100_trees.json"
ORIGINAL = MODELS_DIR / "random_forest_known_country.joblib"
print("Project root:", ROOT)
print("sklearn", sklearn.__version__, "| python", platform.python_version())""")

code("""# ---- identical data / split / features as notebook 05 -----------------------
df = pd.read_parquet(PROCESSED / "ml_dataset.parquet")
FEATURES_A_MODEL = ["age_years", "height", "gender", "country_code",
                    "primary_discipline", "function", "height_missing",
                    "age_outlier", "n_events", "n_events_missing"]
y = df["won_medal"].astype(int)
groups = df["country_code"]

idx = np.arange(len(df))
tr_idx, te_idx = train_test_split(idx, test_size=TEST_SIZE,
                                   random_state=RANDOM_STATE, stratify=y)
ytr, yte = y.iloc[tr_idx], y.iloc[te_idx]
XA = df[FEATURES_A_MODEL]
XA_tr, XA_te = XA.iloc[tr_idx], XA.iloc[te_idx]
print(f"train {len(tr_idx)} (pos {int(ytr.sum())}) | test {len(te_idx)} "
      f"(pos {int(yte.sum())})")""")

code("""# ---- helpers (verbatim from notebook 05) -----------------------------------
NUMERIC = ["age_years", "height", "height_missing", "age_outlier",
           "n_events", "n_events_missing"]
CATEGORICAL = ["gender", "country_code", "primary_discipline", "function"]

def make_pipeline(model, feature_cols):
    num = [c for c in NUMERIC if c in feature_cols]
    cat = [c for c in CATEGORICAL if c in feature_cols]
    pre = ColumnTransformer([
        ("num", Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]), num),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat),
    ])
    return Pipeline([("preprocess", pre), ("model", model)])

def oof_threshold(pipe, Xtr, ytr):
    \"\"\"Pick the F1-best threshold on train out-of-fold probabilities.\"\"\"
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    probs = cross_val_predict(pipe, Xtr, ytr, cv=cv, method="predict_proba")[:, 1]
    best_t, best_f1 = 0.5, -1
    for t in np.round(np.arange(0.1, 0.91, 0.05), 2):
        f1 = f1_score(ytr, (probs >= t).astype(int), zero_division=0)
        if f1 > best_f1:
            best_f1, best_t = f1, t
    return float(best_t), float(best_f1)

def full_metrics(y_true, prob, threshold=0.5):
    pred = (prob >= threshold).astype(int)
    return {
        "accuracy": accuracy_score(y_true, pred),
        "precision": precision_score(y_true, pred, zero_division=0),
        "recall": recall_score(y_true, pred, zero_division=0),
        "f1": f1_score(y_true, pred, zero_division=0),
        "roc_auc": roc_auc_score(y_true, prob),
        "pr_auc": average_precision_score(y_true, prob),
    }

def groupkfold_prauc(model_proto, n_splits=5):
    \"\"\"5-fold GroupKFold by country_code — notebook 05 methodology.\"\"\"
    Xg = df[FEATURES_A_MODEL]
    gkf = GroupKFold(n_splits=n_splits)
    prs, f1s = [], []
    for tr, va in gkf.split(Xg, y, groups=groups):
        import copy
        pipe = make_pipeline(copy.deepcopy(model_proto), FEATURES_A_MODEL)
        pipe.fit(Xg.iloc[tr], y.iloc[tr])
        p = pipe.predict_proba(Xg.iloc[va])[:, 1]
        prs.append(average_precision_score(y.iloc[va], p))
        f1s.append(f1_score(y.iloc[va], pipe.predict(Xg.iloc[va]),
                            zero_division=0))
    return float(np.mean(prs)), float(np.std(prs)), \\
           float(np.mean(f1s)), float(np.std(f1s))

# ---- memory helpers ----------------------------------------------------------
_proc = psutil.Process()
def rss_mb():
    return _proc.memory_info().rss / 1e6
def peak_rss_during(fn, interval=0.02):
    peak = rss_mb()
    stop = threading.Event()
    def poll():
        nonlocal peak
        while not stop.is_set():
            peak = max(peak, rss_mb())
            time.sleep(interval)
    t = threading.Thread(target=poll, daemon=True)
    t.start()
    try:
        result = fn()
    finally:
        stop.set(); t.join(timeout=1)
    return result, peak

print("helpers ready")""")

md("""## Train the 100-tree candidate

`RandomForestClassifier(n_estimators=100, class_weight="balanced_subsample",
random_state=42, n_jobs=-1)` — identical to the shipped Model A except tree
count. OOF threshold is re-derived on *this* model's train folds (not copied
from the 200-tree model).""")

code("""model_100 = make_pipeline(
    RandomForestClassifier(n_estimators=N_ESTIMATORS,
                           class_weight="balanced_subsample",
                           random_state=RANDOM_STATE, n_jobs=-1),
    FEATURES_A_MODEL)

t0 = time.perf_counter()
_, peak_fit = peak_rss_during(lambda: model_100.fit(XA_tr, ytr))
fit_s = time.perf_counter() - t0

thr_100, f1_oof_100 = oof_threshold(model_100, XA_tr, ytr)
print(f"fit {fit_s:.1f}s | OOF-best threshold={thr_100} (OOF F1={f1_oof_100:.3f})")""")

md("""## Evaluate on the held-out test set + NOC-grouped CV""")

code("""# test metrics at the model's own OOF threshold
p_100 = model_100.predict_proba(XA_te)[:, 1]
m_100 = full_metrics(yte, p_100, thr_100)
print("100-tree @ OOF threshold:")
for k, v in m_100.items():
    print(f"  {k:10s} {v:.4f}")

# grouped-by-NOC cross-validation
gkf_mean, gkf_std, gkf_f1, gkf_f1_std = groupkfold_prauc(
    RandomForestClassifier(n_estimators=N_ESTIMATORS,
                           class_weight="balanced_subsample",
                           random_state=RANDOM_STATE, n_jobs=-1))
print(f"GroupKFold-by-NOC: PR-AUC={gkf_mean:.4f}±{gkf_std:.4f}  "
      f"F1={gkf_f1:.4f}±{gkf_f1_std:.4f}")""")

code("""# ---- same evaluation for the shipped 200-tree artifact (read-only) ----------
orig = joblib.load(ORIGINAL)
thr_orig = 0.40  # from models/model_metadata.json (OOF-derived at training time)
p_orig = orig.predict_proba(XA_te)[:, 1]
m_orig = full_metrics(yte, p_orig, thr_orig)
print("shipped 200-tree @ its stored threshold 0.40:")
for k, v in m_orig.items():
    print(f"  {k:10s} {v:.4f}")""")

md("""## Save artifact + metadata, measure load/predict cost""")

code("""# dump the candidate (separate file — original untouched)
joblib.dump(model_100, ARTIFACT)
size_mb = ARTIFACT.stat().st_size / 1e6

# load timing + RSS, then predict timing + RSS
t0 = time.perf_counter()
loaded, peak_load = peak_rss_during(lambda: joblib.load(ARTIFACT))
load_s = time.perf_counter() - t0

t0 = time.perf_counter()
_, peak_pred = peak_rss_during(lambda: loaded.predict_proba(XA_te))
pred_s = time.perf_counter() - t0

# single-row prediction latency (what the dashboard actually does)
row = XA_te.iloc[[0]]
t0 = time.perf_counter()
for _ in range(20):
    loaded.predict_proba(row)
single_ms = (time.perf_counter() - t0) / 20 * 1000

print(f"artifact : {ARTIFACT.name}  ({size_mb:.1f} MB)")
print(f"load     : {load_s:.2f}s  peak_rss={peak_load:.1f} MB")
print(f"predict  : {pred_s:.3f}s on {len(XA_te)} rows  "
      f"peak_rss={peak_pred:.1f} MB")
print(f"single-row predict: {single_ms:.1f} ms")
print(f"original artifact size: {ORIGINAL.stat().st_size/1e6:.1f} MB")""")

code("""# ---- metadata (same schema as model_metadata.json, single-model entry) ------
metadata = {
    "created_at": datetime.now(timezone.utc).isoformat(),
    "project": "Paris 2024 Olympic Athlete Medal Prediction",
    "variant": "compact_model_a_100_trees",
    "supersedes_for_deployment": "random_forest_known_country.joblib (200 trees) "
                                 "remains the default/rollback artifact",
    "target": {
        "name": "won_medal",
        "definition": "1 if athlete appears anywhere in medallists.csv (Option A, "
                       "includes team-event squad members); 0 otherwise",
        "positives": int(y.sum()), "negatives": int((y == 0).sum()),
        "positive_rate": round(float(y.mean()), 4),
    },
    "split": {"method": "stratified random 80/20", "random_state": RANDOM_STATE,
               "train_n": int(len(tr_idx)), "test_n": int(len(te_idx))},
    "environment": {"python": platform.python_version(),
                    "scikit_learn": sklearn.__version__},
    "model": {
        "file": ARTIFACT.name,
        "algorithm": "RandomForestClassifier",
        "n_estimators": N_ESTIMATORS,
        "feature_names": FEATURES_A_MODEL,
        "hyperparameters": {"n_estimators": N_ESTIMATORS,
                            "class_weight": "balanced_subsample",
                            "random_state": RANDOM_STATE, "n_jobs": -1},
        "preprocessing": "ColumnTransformer: median-impute+StandardScaler "
                         "(numeric), OneHotEncoder(handle_unknown='ignore', "
                         "sparse_output=False) (categorical)",
        "recommended_threshold": thr_100,
        "oof_f1_at_threshold": round(f1_oof_100, 4),
        "artifact_size_mb": round(size_mb, 1),
        "load_time_s": round(load_s, 2),
        "single_row_predict_ms": round(single_ms, 1),
        "test_metrics": {k: round(v, 4) for k, v in m_100.items()},
        "groupkfold_by_noc": {"pr_auc_mean": round(gkf_mean, 4),
                              "pr_auc_std": round(gkf_std, 4),
                              "f1_mean": round(gkf_f1, 4),
                              "f1_std": round(gkf_f1_std, 4)},
        "intended_use_case": "Profiling athletes from NOCs seen during training "
                             "(known-country predictions). Compact variant for "
                             "memory-constrained deployments.",
    },
    "comparison_vs_200_tree_baseline": {
        "baseline_test_pr_auc": round(m_orig["pr_auc"], 4),
        "baseline_test_f1": round(m_orig["f1"], 4),
        "baseline_artifact_mb": round(ORIGINAL.stat().st_size / 1e6, 1),
        "delta_test_pr_auc": round(m_100["pr_auc"] - m_orig["pr_auc"], 4),
        "delta_test_f1": round(m_100["f1"] - m_orig["f1"], 4),
    },
    "limitations": [
        "Single Games edition (Paris 2024) — no evidence about future Olympics.",
        "Model A memorizes NOCs seen in training; NOC-grouped PR-AUC (~0.21) "
        "shows poor unseen-country generalization by design.",
        "18.5% positive class — PR-AUC/F1 are the meaningful metrics.",
        "Compact variant trades ~0.004 test PR-AUC for ~50% smaller artifact "
        "and ~50 MB lower resident memory (measured on Windows).",
    ],
}
META_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
print("wrote", META_PATH.name)
print(json.dumps(metadata["comparison_vs_200_tree_baseline"], indent=2))""")

md("""## Interpretation

- **Reproducibility check:** notebook 09 measured test PR-AUC 0.7421 and
  GKF PR-AUC 0.2126 for this exact configuration. This notebook should land
  within noise of those numbers; investigate any deviation > ~0.01.
- The 200-tree original stays the **default and rollback** artifact; the app
  selects the compact variant only via explicit configuration (see
  `app/models.py` and the task report).""")

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python",
                       "name": "python3"},
        "language_info": {"name": "python", "version": "3.13"},
    },
    "nbformat": 4, "nbformat_minor": 5,
}
OUT.write_text(json.dumps(nb, indent=1), encoding="utf-8")
print("wrote", OUT)
