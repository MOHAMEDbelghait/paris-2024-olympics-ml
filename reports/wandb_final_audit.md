# W&B Final Audit — Task 10.1 (Read-Only Verification)

**Audited:** 2026-12-23 · **Entity/project:** `belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml`
**Dashboard:** https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml
**Method:** `wandb.Api()` read-only queries (runs, sweep, artifacts, run files) + local file inspection. No runs created, nothing uploaded or modified. API key never printed or stored.

---

## 1. Experiment runs — **PASS**

All six baseline runs exist, `state=finished`, with correct model/feature-set configs and metrics matching Task 7 (`reports/model_comparison.md`). Each run has 2 media files (ROC+PR curves figure, confusion matrix).

| run | PR-AUC | F1 | duration (s) |
|---|---|---|---|
| LogisticRegression_A_basic | 0.386 | 0.459 | 0.19 |
| DecisionTree_A_basic | 0.419 | 0.452 | 0.15 |
| RandomForest_A_basic | 0.716 | 0.665 | 0.78 |
| LogisticRegression_B_extended | 0.420 | 0.477 | 0.27 |
| DecisionTree_B_extended | 0.420 | 0.460 | 0.12 |
| RandomForest_B_extended | **0.746** | **0.682** | 0.72 |

Coverage: all 3 algorithms × both feature sets. ✅

*Caveat (cosmetic):* one crashed duplicate `LogisticRegression_A_basic` (fasd9fz4) and 3 crashed sweep-trial stubs from the first failed agent attempt remain in the project.

## 2. Sweep — **PASS (with correction)**

- **Actual sweep: `8mi9nb7r`** — state `RUNNING` (agent reached its 10-trial count; the sweep object never transitions to "finished" — cosmetic).
- **`aico8eer` is the ABORTED first attempt** — only 3 crashed trials, no metrics. `reports/wandb_experiment_report.md` cites the wrong ID and must be corrected.
- Config verified: `method=random`, metric `val_pr_auc` maximize, `n_estimators {100,200,300}` × `max_depth {5,10,15,"None"}` × `min_samples_leaf {1,2,5}` — matches spec.
- All **10 trials finished**; best = **copper-sweep-8** (`n_estimators=200, max_depth=None, min_samples_leaf=2`), val PR-AUC **0.6766**.
- **Train-only CV verified in notebook source:** `cross_val_predict(..., cv=StratifiedKFold(3), df[FEATURES_SET_B].iloc[tr_idx])` — test indices never enter the sweep function.
- **Test-after-selection verified:** `RF_sweep_best_test_eval` (finished) trained/evaluated only after `best_cfg` was chosen; test metrics acc 0.868 / PR-AUC 0.733 logged there.

*Action:* update report sweep URL/ID to `8mi9nb7r`; optionally delete crashed `aico8eer` trials in UI.

## 3. Dataset artifact — **PASS**

`olympics_ml_dataset:v0` (type `dataset`, alias `latest`) exists with:
- Files: `ml_dataset.parquet` (312,857 B) + `ml_data_dictionary.md` (1,525 B)
- Metadata: target `won_medal (Option A)`, positive_rate 0.1848, 11,113×16, full Set-B feature list, preparation notes, source attribution.

## 4. Model artifacts — **PARTIAL**

- `athlete-medal-rf-known-country:v0` — contains `random_forest_known_country.joblib` (96.2 MB) + `model_metadata.json`; metadata has algorithm, 10 feature names, threshold 0.4, test metrics (PR-AUC 0.7464 — matches), use case, limitations, and `dataset` lineage → `olympics_ml_dataset:latest`. ✅
- `athlete-medal-logreg-unseen-country:v0` — contains `logistic_regression_unseen_country.joblib` + `model_metadata.json`; same structure, threshold 0.5, PR-AUC 0.3085. ✅
- **Registry: UNVERIFIED.** `run.link_artifact` was attempted, but the public API cannot confirm portfolio/registry membership, and the link step was skipped on re-runs (`continue` before link for pre-existing artifacts). **Action:** open each artifact in the UI → *Add to Registry* if not already listed. Do not assume registration is complete.

## 5. Inference logging — **PASS**

Run `inference_logging_example` (finished, job `inference-demo`) contains table `inference_records` with **exactly 5 rows** and all required fields: `model`, `model_version`, `athlete_index_in_test_set` (positional index only — no names/PII), `prediction_probability`, `predicted_class`, `timestamp_utc`, `inference_latency_ms` (~37–52 ms), `user_feedback` (null). Demo only — no production monitoring claimed or implied.

## 6. Threshold consistency — **PASS**

- `04_model_explainability.ipynb` output: LogReg (Feature Set B **with** `country_code`) best OOF threshold = **0.55** (F1 0.455).
- `05_final_models.ipynb` output: Model B LogReg (**without** `country_code`) OOF-best = **0.50** (F1 0.379).
- `models/model_metadata.json`: Model A = 0.4, Model B = **0.5** + `threshold_note` documenting the discrepancy.
- Explanation verified by recomputation in nb06 §10: identical OOF procedure; the difference is the feature set, not an error. Saved pipeline and report agree.

## 7. Local deliverables — **PARTIAL**

- `notebooks/06_wandb_experiments.ipynb` — exists, executed end-to-end, outputs saved. ✅
- `reports/wandb_experiment_report.md` — exists but **contains inaccuracies**: wrong sweep ID (`aico8eer` → should be `8mi9nb7r`), claims the `sweep_trials` table was logged (it was not — see below), and implies registry linking succeeded (unverified). **Action:** correct the report.
- **Missing on W&B:** the `sweep_trials` table — its only run (`s476d5ae`) crashed on a wandb.Table type conflict and a notebook guard then skipped recreation. The 10-trial data IS recoverable from run configs/history, but the table artifact was never uploaded.
- **Credentials:** clean. No API key material in notebooks, reports, src, or requirements — only the env-var *name* `WANDB_API_KEY` is referenced. `notebooks/wandb/` local run logs exist (gitignored via `wandb/` pattern; no git repo initialized anyway).

---

## Task 13.9 update — gaps closed (2026-12-31)

The two open items from this audit are now resolved:

1. **Sweep ID:** `wandb_experiment_report.md` corrected earlier; successful
   sweep is `8mi9nb7r` (10 finished trials, best val PR-AUC 0.6766).
2. **Model Registry: VERIFIED COMPLETE.** Registry `model-registry` was
   created and both artifact versions linked:
   `athlete-medal-rf-known-country:v0` and
   `athlete-medal-logreg-unseen-country:v0`, aliases `production`+`latest`,
   verified via API (`is_link=True`, source = original project artifacts).
   Dataset artifact `olympics_ml_dataset:v0` still accessible.
3. **New since audit:** learning-curves run `learning_curves_v1`
   (`0qi3w2kq`) and opt-in live inference monitoring (`app/monitoring.py`,
   run `live_inference_v1`) — see `wandb_experiment_report.md` §Task 13.9.

## Overall assessment

**Task 10 is ~90% complete — proceed to Gradio, but close these gaps first (all minor):**

1. Fix `reports/wandb_experiment_report.md`: sweep ID → `8mi9nb7r`, correct sweep URL, remove/adjust the `sweep_trials` table claim, soften registry claim to "pending manual verification."
2. Optionally re-log the sweep-trials table or accept the data living in run configs (defensible either way).
3. Manually verify/add the two model artifacts to the W&B Model Registry in the UI.
4. Housekeeping (optional): delete crashed debug runs (`aico8eer` trials, `LogisticRegression_A_basic` stub, duplicate `final_models_v1`).

Nothing blocks the Gradio dashboard — all model artifacts and metadata are verified intact.
