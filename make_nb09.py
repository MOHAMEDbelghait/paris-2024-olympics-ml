"""Generate notebooks/09_render_memory_optimization.ipynb (Task 13.16.1)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "notebooks" / "09_render_memory_optimization.ipynb"

cells = []

def md(src):
    cells.append({"cell_type": "markdown", "metadata": {},
                  "source": src.strip("\n").splitlines(True)})

def code(src):
    cells.append({"cell_type": "code", "metadata": {},
                  "execution_count": None, "outputs": [],
                  "source": src.strip("\n").splitlines(True)})

md("""# 09 — Render Memory Optimization: Compact Random Forest Search

**Task 13.16.1.** Goal: find the smallest Random Forest variant of **Model A**
(known-country medal prediction) that keeps useful predictive performance, so the
full Gradio dashboard can fit inside Render Free's **512 MB** RAM.

- Same dataset, target (`won_medal`), features (Set B, 10 incl. `country_code`),
  preprocessing, stratified 80/20 split (`random_state=42`) and OOF-threshold
  methodology as notebook 05.
- Candidates vary only `n_estimators`, `max_depth`, `min_samples_leaf`.
- Every candidate records: artifact size, fit/load/predict time, peak RSS,
  test metrics at its own OOF threshold, and grouped-by-NOC (GroupKFold)
  PR-AUC — the generalization metric that matters for deployment.
- **The original Model A artifact is never modified.** Candidates are written to
  `models/experiments/render_memory/` (git-ignored).""")

code("""import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import psutil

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

ROOT = Path.cwd()
if not (ROOT / "data" / "processed").exists():
    ROOT = ROOT.parent
PROCESSED = ROOT / "data" / "processed"
MODELS_DIR = ROOT / "models"
EXPERIMENTS_DIR = MODELS_DIR / "experiments" / "render_memory"
EXPERIMENTS_DIR.mkdir(parents=True, exist_ok=True)
print("Project root:", ROOT)
print("Candidates dir:", EXPERIMENTS_DIR)

# ---- identical data / split / features as notebook 05 -----------------------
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

code("""# ---- helpers (same preprocessing as notebook 05) ---------------------------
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
    \"\"\"5-fold GroupKFold by country_code — same methodology as notebook 05.\"\"\"
    Xg = df[FEATURES_A_MODEL]
    gkf = GroupKFold(n_splits=n_splits)
    prs = []
    for tr, va in gkf.split(Xg, y, groups=groups):
        import copy
        pipe = make_pipeline(copy.deepcopy(model_proto), FEATURES_A_MODEL)
        pipe.fit(Xg.iloc[tr], y.iloc[tr])
        p = pipe.predict_proba(Xg.iloc[va])[:, 1]
        prs.append(average_precision_score(y.iloc[va], p))
    return float(np.mean(prs)), float(np.std(prs))

# ---- memory helpers ----------------------------------------------------------
_proc = psutil.Process()

def rss_mb():
    return _proc.memory_info().rss / 1e6

def peak_rss_during(fn, interval=0.02):
    \"\"\"Run fn() while a thread samples RSS; return (result, peak_rss_mb).\"\"\"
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
        stop.set()
        t.join(timeout=1)
    return result, peak

print("helpers ready")""")

md("""## Candidate grid

Baseline = the shipped Model A (`n_estimators=200`, all other defaults).
Smaller forests and depth/leaf constraints are evaluated on identical data.""")

code("""CANDIDATES = [
    ("baseline_200",        dict(n_estimators=200)),
    ("rf_100",              dict(n_estimators=100)),
    ("rf_75",               dict(n_estimators=75)),
    ("rf_50",               dict(n_estimators=50)),
    ("rf_100_d15",          dict(n_estimators=100, max_depth=15)),
    ("rf_50_d15",           dict(n_estimators=50,  max_depth=15)),
    ("rf_100_leaf2",        dict(n_estimators=100, min_samples_leaf=2)),
    ("rf_50_leaf2",         dict(n_estimators=50,  min_samples_leaf=2)),
    ("rf_50_d10_leaf2",     dict(n_estimators=50,  max_depth=10, min_samples_leaf=2)),
]

def rf_proto(**kw):
    kw.setdefault("class_weight", "balanced_subsample")
    kw.setdefault("random_state", RANDOM_STATE)
    kw.setdefault("n_jobs", -1)
    return RandomForestClassifier(**kw)

results = []
for name, kw in CANDIDATES:
    proto = rf_proto(**kw)
    pipe = make_pipeline(proto, FEATURES_A_MODEL)
    rss0 = rss_mb()

    # 1) fit (timed, peak RSS sampled)
    t0 = time.perf_counter()
    _, peak_fit = peak_rss_during(lambda: pipe.fit(XA_tr, ytr))
    fit_s = time.perf_counter() - t0

    # 2) OOF threshold on train (methodology identical to notebook 05)
    thr, f1_oof = oof_threshold(pipe, XA_tr, ytr)

    # 3) artifact size + dump
    art_path = EXPERIMENTS_DIR / f"{name}.joblib"
    joblib.dump(pipe, art_path)
    size_mb = art_path.stat().st_size / 1e6

    # 4) load time + predict time + peak RSS on test set
    t0 = time.perf_counter()
    loaded, _ = peak_rss_during(lambda: joblib.load(art_path))
    load_s = time.perf_counter() - t0

    Xte_small = XA_te.iloc[:200]
    t0 = time.perf_counter()
    _, peak_pred = peak_rss_during(lambda: loaded.predict_proba(XA_te))
    pred_s = time.perf_counter() - t0
    _ = loaded.predict_proba(Xte_small)  # warm single-row-ish latency check

    # 5) test metrics at OOF threshold
    p = loaded.predict_proba(XA_te)[:, 1]
    m = full_metrics(yte, p, thr)

    # 6) grouped-by-NOC CV PR-AUC
    gkf_mean, gkf_std = groupkfold_prauc(rf_proto(**kw))

    results.append({
        "candidate": name, **kw,
        "artifact_mb": round(size_mb, 1),
        "fit_s": round(fit_s, 1),
        "load_s": round(load_s, 2),
        "predict_s": round(pred_s, 3),
        "peak_fit_mb": round(peak_fit, 1),
        "peak_pred_mb": round(peak_pred, 1),
        "rss_start_mb": round(rss0, 1),
        "oof_threshold": thr,
        "test_pr_auc": round(m["pr_auc"], 4),
        "test_f1": round(m["f1"], 4),
        "test_recall": round(m["recall"], 4),
        "gkf_pr_auc": round(gkf_mean, 4),
        "gkf_pr_auc_std": round(gkf_std, 4),
    })
    print(f"{name:16s} size={size_mb:6.1f}MB fit={fit_s:5.1f}s "
          f"PR-AUC={m['pr_auc']:.4f} GKF={gkf_mean:.4f}")

res_df = pd.DataFrame(results)
res_df.to_csv(EXPERIMENTS_DIR / "experiment_results.csv", index=False)
print("\\nDone:", len(res_df), "candidates")""")

code("""# ---- results table, smallest artifact first -------------------------------
pd.set_option("display.width", 200)
cols = ["candidate", "n_estimators", "max_depth", "min_samples_leaf",
        "artifact_mb", "fit_s", "load_s", "predict_s",
        "peak_fit_mb", "peak_pred_mb",
        "test_pr_auc", "test_f1", "test_recall", "gkf_pr_auc", "gkf_pr_auc_std"]
print(res_df[cols].sort_values("artifact_mb").to_string(index=False))""")

code("""# ---- comparison vs the shipped baseline ------------------------------------
base = res_df[res_df.candidate == "baseline_200"].iloc[0]
cmp_df = res_df.copy()
for col in ["artifact_mb", "test_pr_auc", "test_f1", "test_recall",
            "gkf_pr_auc", "peak_fit_mb", "peak_pred_mb"]:
    cmp_df[f"d_{col}"] = (cmp_df[col] - base[col]).round(4)
cmp_df["size_reduction_pct"] = ((1 - cmp_df.artifact_mb / base.artifact_mb) * 100).round(1)
show = ["candidate", "artifact_mb", "size_reduction_pct",
        "d_test_pr_auc", "d_test_f1", "d_test_recall", "d_gkf_pr_auc",
        "d_peak_fit_mb", "d_peak_pred_mb"]
print(cmp_df[show].sort_values("artifact_mb").to_string(index=False))""")

code("""# ---- serialization check: does joblib compression reduce *memory*? ----------
# compress only shrinks the file on disk; the loaded object is identical in RAM.
# Verify on the baseline candidate: uncompressed vs compress=3.
import joblib as _jl
probe = make_pipeline(rf_proto(n_estimators=50), FEATURES_A_MODEL)
probe.fit(XA_tr.iloc[:2000], ytr.iloc[:2000])  # small probe, fast
for comp in [0, 3]:
    p = EXPERIMENTS_DIR / f"_probe_c{comp}.joblib"
    _jl.dump(probe, p, compress=comp)
    sz = p.stat().st_size / 1e6
    _, peak = peak_rss_during(lambda: _jl.load(p))
    print(f"compress={comp}: file={sz:.2f}MB  peak_load_rss={peak:.1f}MB")""")

md("""## Interpretation guide

- **Artifact size** drives disk + load-time RAM; **peak_fit_mb / peak_pred_mb**
  are the numbers that matter for Render's 512 MB ceiling (Windows measurements —
  treat as directional, not a guarantee; Render must be tested directly).
- **gkf_pr_auc** (grouped by `country_code`) is the honest generalization metric —
  a smaller forest that loses NOC-level generalization is not a win.
- The baseline row (`baseline_200`) should reproduce the shipped Model A's
  test PR-AUC ≈ 0.746; any drift indicates a methodology bug, not a real result.""")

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
