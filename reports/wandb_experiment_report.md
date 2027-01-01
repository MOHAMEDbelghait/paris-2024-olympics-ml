# W&B Experiment Report — Paris 2024 Athlete Medal Prediction

**Status: COMPLETE (verified by read-only audit — see `reports/wandb_final_audit.md`).** Experiments, sweep, dataset/model artifacts, evaluation figures, and the inference-logging demo are live on W&B. Two items remain manually verifiable in the UI (see Registry section).

## W&B project

- **Entity:** `belghaitmohamed1-ooooooooooozyy`
- **Project:** `paris-2024-olympics-ml`
- **Dashboard:** https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml
- **Note:** `wandb 0.32.0` defaults to the CoreWeave-hosted W&B backend (`api.forge.coreweave.com`); this is the official endpoint for new SDK versions.

## Tracked experiments (Task 7 reproduction)

6 finished runs — one per model × feature set, each logging hyperparameters, train/test sizes, accuracy, precision, recall, F1, ROC-AUC, PR-AUC, training duration, ROC+PR curve, and confusion matrix. Verified metrics (PR-AUC / F1):

| run | feature set | PR-AUC | F1 |
|---|---|---|---|
| LogisticRegression_A_basic | A | 0.386 | 0.459 |
| DecisionTree_A_basic | A | 0.419 | 0.452 |
| RandomForest_A_basic | A | 0.716 | 0.665 |
| LogisticRegression_B_extended | B | 0.420 | 0.477 |
| DecisionTree_B_extended | B | 0.420 | 0.460 |
| RandomForest_B_extended | B | **0.746** | **0.682** |

Consistent with `reports/model_comparison.md`. (Cosmetic: one crashed duplicate `LogisticRegression_A_basic` stub remains from an early failed attempt.)

## Hyperparameter sweep

- **Sweep ID: `8mi9nb7r`** — https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml/sweeps/8mi9nb7r
- **Correction:** `aico8eer` was an **aborted first attempt** (agent killed after 3 crashed trials; no metrics). The successful sweep is `8mi9nb7r`.
- **Controller state:** all **10 trials finished**, but the parent sweep object still reported `RUNNING` at audit time (the agent reached its trial count; this is cosmetic, not a failure).
- **Config:** random search, `n_estimators {100,200,300}` × `max_depth {5,10,15,None}` × `min_samples_leaf {1,2,5}`, metric = **validation PR-AUC** (3-fold stratified CV on train only; test untouched until the final evaluation).

**Trial results (validation PR-AUC, descending):**

| rank | trial | n_est | max_depth | min_leaf | val PR-AUC |
|---|---|---|---|---|---|
| 1 | copper-sweep-8 | 200 | None | 2 | **0.6766** |
| 2 | comfy-sweep-2 | 300 | 15 | 1 | 0.6247 |
| 3 | neat-sweep-4 | 200 | 15 | 1 | 0.6204 |
| 4–5 | unique-sweep-9 / drawn-sweep-5 | 200/300 | 15 | 2 | 0.5687 |
| 6 | cerulean-sweep-1 | 100 | 10 | 2 | 0.5054 |
| 7 | ethereal-sweep-7 | 300 | 15 | 5 | 0.4790 |
| 8 | drawn-sweep-1 | 300 | 10 | 5 | 0.4494 |
| 9 | young-sweep-10 | 100 | 5 | 2 | 0.4364 |
| 10 | classic-sweep-6 | 300 | 5 | 5 | 0.4091 |

**Best configuration:** `n_estimators=200`, `max_depth=None`, `min_samples_leaf=2` — **validation PR-AUC 0.6766**.

**Held-out test evaluation (after selection only):** run `RF_sweep_best_test_eval` — accuracy 0.868, precision 0.623, recall 0.720, F1 0.668, ROC-AUC 0.882, **test PR-AUC 0.733**. The test metric is reported separately and was never used for selection; it remains slightly below the production RF (0.746), so the Task 9 artifacts stay recommended.

**Sweep-trials table:** the planned `sweep_trials` W&B table **failed to upload** (a `wandb.Table` type conflict crashed its run). No replacement table exists. All trial configurations and validation metrics remain available through the individual sweep runs listed above.

## Dataset artifact

- `olympics_ml_dataset:v0` (type `dataset`, alias `latest`) — verified via API: contains `ml_dataset.parquet` (312,857 B) + `ml_data_dictionary.md`, with metadata documenting target (`won_medal`, Option A), 18.5% positive rate, 11,113×16 dimensions, Set-B feature names, and preparation decisions. Uploaded via run `ml_dataset_v1`.

## Model artifacts

| artifact | version | verified contents |
|---|---|---|
| `athlete-medal-rf-known-country` | v0 (`latest`) | `random_forest_known_country.joblib` (96.2 MB) + `model_metadata.json` |
| `athlete-medal-logreg-unseen-country` | v0 (`latest`) | `logistic_regression_unseen_country.joblib` + `model_metadata.json` |

Both artifacts' metadata verified: algorithm, feature names, recommended threshold (0.4 / 0.5), test metrics, intended use case, limitations, and **dataset lineage** → `olympics_ml_dataset:latest`. Local `.joblib` files untouched.

**Registry status: UNVERIFIED — manual action required.** Artifacts are uploaded and browsable under the project's Artifacts panel, but membership in the W&B Model Registry could not be confirmed programmatically (`link_artifact` was attempted; verification pending). **Action:** open each artifact in the UI and use *Add to Registry* if not already listed. Do not assume registration is complete.

## Evaluation visualizations

Run `final_model_evaluation_figures` (finished): ROC+PR curves and confusion matrices for both final models + grouped RF feature-importance chart — 5 media files synced. (These replace neural-network loss curves, which don't exist for classical ML.) The `sweep_trials` table described above failed to upload; trial data lives in the individual sweep runs instead.

## Inference logging demo

Run `inference_logging_example` (finished): verified W&B table with **5 records** — model name, model version, prediction probability, predicted class, UTC timestamp, inference latency (~37–52 ms), and optional `user_feedback` (null). Uses positional test-set indices only — no personal identifiers. **Demo only — no production monitoring is active or claimed.**

## Threshold discrepancy — RESOLVED

Task 8 reported LogReg threshold **0.55**; Task 9 Model B metadata says **0.50**. Recomputed in notebook §10: 0.55 belongs to LogReg **with** `country_code` (Task 8 variant); **0.50 is correct** for the saved Model B which excludes `country_code`. `model_metadata.json` carries a clarifying `threshold_note` (value unchanged).

## Task 13.9 additions — learning curves, registry, live monitoring

### Learning curves (classical ML)

Notebook 06 §11 adds **classical-ML learning curves** (not neural-network
epoch loss — our models have no epochs). `sklearn.learning_curve` on the
**training split only** (`tr_idx`, 8,890 rows; test untouched): train sizes
25/50/75/100%, 3-fold stratified CV, scorers `neg_log_loss` +
`average_precision`, for both final model specs (RF+country, LogReg no
country). Run **`learning_curves_v1`** (`0qi3w2kq`, finished):

- Model A val PR-AUC rises 0.573 → 0.718 with data size (data-limited-ish);
  Model B val PR-AUC ~0.27–0.29 flat (feature-limited, not data-limited).
- Figure: `reports/figures/fig_learning_curves.png` (also logged as media).

### Model Registry — VERIFIED COMPLETE (was unverified)

Registry **`model-registry`** created in org `belghaitmohamed1-ooooooooooozyy-org`.
Both artifact versions linked as registry collections with aliases
`production` + `latest`, pointing at the original project artifacts
(lineage preserved, nothing retrained/re-uploaded):

| Collection | Linked version | Source artifact |
|---|---|---|
| `athlete-medal-rf-known-country` | v0 | `paris-2024-olympics-ml/athlete-medal-rf-known-country:v0` |
| `athlete-medal-logreg-unseen-country` | v0 | `paris-2024-olympics-ml/athlete-medal-logreg-unseen-country:v0` |

Registry URL: https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy-org/wandb-registry-model-registry
Dataset artifact `olympics_ml_dataset:v0` remains accessible in the project.

### Live inference monitoring (app-side, opt-in)

`app/monitoring.py` + dashboard integration: predictions on the
classification tab can log **anonymous** events to W&B run
`live_inference_v1` (job_type `inference-monitoring`). Disabled by default;
enable with `WANDB_LOG_INFERENCE=1` (+ optional `WANDB_ENTITY`,
`WANDB_PROJECT`). Verified end-to-end: run `v19osj07` (finished) contains
`inference/probability`, `inference/predicted_medalist`,
`inference/latency_ms`, `inference/model_*`, `monitor/*` distribution
counts, feedback counters, and an `inference_events` wandb.Table.

- **Latency** measured with `time.perf_counter()` around the pipeline
  `predict_proba` call only — NOT browser/network time. First call in a
  process includes the one-time joblib model load (~1.7 s for the 96 MB RF);
  warm calls are single-digit ms.
- **Privacy:** events carry only coarse bins (age/height bands, gender,
  NOC, discipline, function) + probability/class/threshold/latency/event
  id. No names, athlete codes, or free text. Optional 👍/👎 feedback binds
  to the event id only.
- **Distributions:** every 25 events (and on close) a `wandb.Table` of the
  session window plus `monitor/*` count metrics (class counts, prob
  histogram bins, per-feature bin counts, feedback totals) are logged.
  This is **descriptive** distribution monitoring — not formal drift
  detection; no statistical test is claimed.
- If W&B is unavailable/unauthenticated the dashboard shows an explicit
  status and predictions are unaffected (smoke-tested).

## Housekeeping notes

- Notebook is idempotent: re-execution skips already-uploaded runs/artifacts.
- Crashed/orphaned debug runs exist (`aico8eer` sweep trials, `LogisticRegression_A_basic` stub, `sweep_trials` crashed run, duplicate `final_models_v1` runs) — cosmetic; deletable in the UI.
- No credentials in notebooks, reports, or source — only the `WANDB_API_KEY` env-var name is referenced. Local run logs in `notebooks/wandb/` are covered by the `wandb/` gitignore pattern.
