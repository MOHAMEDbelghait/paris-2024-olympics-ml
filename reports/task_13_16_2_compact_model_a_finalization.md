# Task 13.16.2 — Compact Model A (100-tree Random Forest) Finalization

**Branch:** `feature/render-memory-optimization`
**Starting commit:** `26e5ca3` · **Ending commit:** see git log
**Date:** session

---

## 1. Git state

- Branch verified: `feature/render-memory-optimization`, clean tree at `26e5ca3`.
- `dev`/`main` untouched; no PR, no merge, no deploy.
- **Rollback preserved:** `models/random_forest_known_country.joblib`
  (200 trees, 96.2 MB) is byte-identical to the shipped artifact and remains
  the **default** selection.

## 2. New artifacts

| File | Size | Tracking |
|---|---:|---|
| `models/random_forest_known_country_100_trees.joblib` | **48.2 MB** | Git LFS (`models/*.joblib`) |
| `models/model_metadata_100_trees.json` | 2.7 KB | regular git |

Trained in `notebooks/10_compact_model_a_finalization.ipynb` (executed,
outputs embedded; generator `make_nb10.py`).

## 3. Model configuration

`RandomForestClassifier(n_estimators=100, class_weight="balanced_subsample",
random_state=42, n_jobs=-1)` inside the identical notebook-05 pipeline:
median-impute + StandardScaler (numeric), OneHotEncoder
`handle_unknown="ignore"`, `sparse_output=False` (categorical); Set-B features
(10 incl. `country_code`); stratified 80/20 split `random_state=42`.

**Environment note:** the first nbconvert run used the system `python3`
kernelspec (sklearn 1.9.1) and failed to unpickle the shipped 1.10.0 artifact.
Re-executed with the `seds-venv` kernelspec (sklearn **1.10.0**, matching the
original training env). Notebook 09's experiment runs used the 1.9.1 kernel —
its metrics reproduced exactly here under 1.10.0, so results are consistent.

## 4. Evaluation — original vs compact (same held-out test split)

| Metric | 200-tree (shipped) | 100-tree (new) | Δ |
|---|---:|---:|---:|
| Test PR-AUC | 0.7464 | **0.7421** | −0.0042 |
| Test F1 | 0.6807 | 0.6762 | −0.0044 |
| Test precision | 0.7400 | 0.7296 | −0.0104 |
| Test recall | 0.6302 | 0.6302 | 0.0000 |
| Test ROC-AUC | 0.8794 | 0.8792 | −0.0002 |
| Test accuracy | 0.8907 | 0.8884 | −0.0023 |
| **OOF threshold** | 0.40 | **0.40** | same |
| OOF F1 @ threshold | — | 0.683 | — |
| **GKF-by-NOC PR-AUC** | 0.2121 | **0.2126** | +0.0005 |
| GKF-by-NOC F1 | — | 0.0138 ± 0.0093 | — |

Reproduces notebook 09 exactly (PR-AUC 0.7421, GKF 0.2126) — no deviation.

**Threshold:** re-derived via the original OOF procedure on the 100-tree
model's own train folds → **0.40**, identical to the 200-tree threshold.
Not copied blindly; independently validated.

**Limitations preserved:** NOC-grouped PR-AUC ≈ 0.21 confirms Model A
memorizes training countries — documented in metadata; no unseen-country
claims made.

## 5. Artifact size & inference cost

| | 200-tree | 100-tree |
|---|---:|---:|
| Artifact file | 96.2 MB | **48.2 MB (−50%)** |
| Load time | ~0.17 s | 0.10 s |
| Predict (2223 rows) | ~0.08 s | 0.062 s |
| Single-row predict | — | 29.2 ms |

## 6. App memory measurement (`measure_stages.py`, Windows RSS)

| Stage | 200-tree | 100-tree (`MODEL_A_VARIANT=compact`) |
|---|---:|---:|
| Model A load+predict RSS | 424.4 MB | **374.4 MB (−50 MB)** |
| Final RSS (after 5 repeats) | 424.5 MB | 374.5 MB |
| **Peak working set** | **512.9 MB** | **416.1 MB (−96.8 MB)** |

The compact model moves the Windows peak ~97 MB below the previous
measurement — now ~96 MB of headroom under 512 MB *on Windows*. Render's
cgroup accounting differs; **Render compatibility is NOT claimed** until a
real deploy test.

## 7. Integration changes — `app/models.py` only

- `MODEL_A_FILE_ORIGINAL` / `MODEL_A_FILE_COMPACT` constants.
- `_model_a_file()`: reads `MODEL_A_VARIANT` env var; `"compact"`/`"100"`/
  `"rf100"` → compact artifact; **anything else (incl. unset) → original**.
- `_artifact_file(key)` resolves per call; Model B path unchanged.
- `load_model` cache is now keyed by **resolved filename**, so both variants
  can coexist and switching env mid-process can never return the wrong model.
- No UI changes, no new dashboard controls, no new abstractions — env-var
  only, invisible to users.

## 8. Test results

- `python -m app.smoke_test` → **all pass** (default and
  `MODEL_A_VARIANT=compact`).
- Variant switching in one process: both artifacts loaded side-by-side under
  distinct cache keys; probabilities differ as expected (e.g. 0.79 vs 0.81);
  switching back returns the original's exact probabilities.
- Invalid `MODEL_A_VARIANT` → falls back to original ✅
- Model B predictions unchanged (p=0.6349 / 0.104 paths intact) ✅
- Feature importance works for compact variant (261 features) ✅
- Unknown category (`ZZZ`, unseen discipline) → predicts normally via
  `handle_unknown="ignore"` ✅; missing age → validation error ✅
- Repeated predictions: no RSS growth ✅
- `git diff --check` clean; original `.joblib` files unmodified ✅
- New artifact confirmed LFS-tracked ✅

## 9. Known limitations

- ~0.004 test PR-AUC / ~0.004 F1 cost vs baseline — small but real; the
  trade is ~50 MB RAM for it.
- NOC-grouped generalization remains poor (~0.21) — unchanged by design.
- Windows RSS ≠ Render memory; headroom estimate is directional only.
- `model_metadata.json` still describes the 200-tree model (it remains the
  default); the compact model has its own `model_metadata_100_trees.json`.
  Dashboard eval-markdown therefore still shows baseline metrics — correct,
  since the default artifact is unchanged.

## 10. Recommended next step

Render deployment test on this branch: set `MODEL_A_VARIANT=compact` in the
Render env (or a staging service), deploy, and measure real cgroup peak +
Model A predict behavior. If it fits with margin → keep compact as default
in a follow-up; if not → fall back (`MODEL_A_VARIANT` unset) or evaluate
`rf_50` (17 MB artifact, −0.009 PR-AUC) from notebook 09.
