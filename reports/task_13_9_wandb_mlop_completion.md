# Task 13.9 — W&B MLOps, Model Registry & Live Monitoring

Date: 2026-12-31. Project: `belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml`
Dashboard: https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml

## 1. Existing W&B work verified

- 6 baseline runs (3 algorithms × 2 feature sets) — finished, metrics match
  `model_comparison.md`.
- Sweep **`8mi9nb7r`** — 10 finished trials, best val PR-AUC 0.6766.
- Dataset artifact `olympics_ml_dataset:v0` — accessible.
- Model artifacts `athlete-medal-rf-known-country:v0` and
  `athlete-medal-logreg-unseen-country:v0` — intact, lineage preserved.
- No duplicate runs/artifacts were created for existing experiments.

## 2. Learning curves

Notebook 06 gained §11 "Learning curves (classical ML)". Classical ML has
no epochs, so instead of fake loss curves we computed real **learning
curves**: `sklearn.learning_curve` on the training split only (8,890 rows;
held-out test untouched), train sizes 25/50/75/100%, 3-fold stratified CV,
scorers `neg_log_loss` and `average_precision`, for both final model specs.

Results (run **`learning_curves_v1`**, id `0qi3w2kq`, finished):

| Model | val PR-AUC @25% → @100% | Reading |
|---|---|---|
| RF + country (A) | 0.573 → 0.718 | still improving with data — data-limited |
| LogReg, no country (B) | 0.268 → 0.286 | flat — feature-limited, not data-limited |

Figure saved to `reports/figures/fig_learning_curves.png` and logged as W&B
media. All 8 metric series logged cleanly (an initial `step=` collision was
fixed by logging `train_size_frac` as a field instead — verified in run
history).

## 3. Model Registry — verified complete

Registry `model-registry` created (org
`belghaitmohamed1-ooooooooooozyy-org`); both existing artifact versions
linked — no retraining, no re-upload:

- Collection `athlete-medal-rf-known-country` → v0 (aliases
  `production`, `latest`), `is_link=True`, source =
  `paris-2024-olympics-ml/athlete-medal-rf-known-country:v0`
- Collection `athlete-medal-logreg-unseen-country` → v0 (same aliases),
  source = `paris-2024-olympics-ml/athlete-medal-logreg-unseen-country:v0`

Registry URL:
https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy-org/wandb-registry-model-registry

The earlier "registry unverified" caveat in `wandb_final_audit.md` is
resolved (audit updated).

## 4. Live inference monitoring — `app/monitoring.py`

Opt-in, off by default (`WANDB_LOG_INFERENCE=1|true|yes`; optional
`WANDB_ENTITY`, `WANDB_PROJECT`, `WANDB_API_KEY`). Integrated into the
classification predict flow only; clustering/regression untouched.

- Per prediction: `time.perf_counter()` around `predict_proba` →
  `inference_latency_ms` (model inference only — explicitly NOT
  browser/network time; first call per process includes the one-time
  joblib load, ~1.7 s for the 96 MB RF, warm calls are ms).
- Event fields: `event_id`, `seq`, `timestamp_utc`, `model`,
  `predicted_class`, `probability`, `threshold`, `latency_ms`, coarse
  features (`age_bin`, `height_bin`, `gender`, `country_code`,
  `discipline`, `function`).
- Invalid inputs are never logged.
- If W&B is missing/unauthenticated: status line reports it, predictions
  unaffected, nothing crashes (smoke-tested with a failing `wandb.init`).
- Run lifecycle: `atexit` hook flushes the event table and finishes the run
  (prevents "failed" runs on abrupt exit — verified).

## 5. Prediction distribution monitoring

Every 25 events and on exit: an `inference_events` `wandb.Table` (full
session window) plus `monitor/*` metrics — total events, predicted-class
counts, mean probability, mean latency, per-value counts for every coarse
feature, a fixed 10-bin probability histogram, and feedback counters.
Per-event time series (`inference/probability`, `latency_ms`,
`predicted_medalist`) plot directly in the run workspace.

Verified live: run `live_inference_v1` / `v19osj07` (finished) contains the
inference metrics, monitor counts, feedback counter, and the events table.

**Scope honesty:** this is descriptive distribution monitoring (counts,
histograms, means over time). It is **not** formal drift detection — no
statistical test (e.g. PSI, KS) is implemented or claimed. Comparing
observed bins to `ml_dataset` marginals is possible from the logged table
but left as documented manual inspection.

## 6. Latency monitoring

`inference/latency_ms` logged per event → time-series in W&B. Documented
distinction: measures the sklearn pipeline call only.

## 7. User feedback

"Helpful" / "Not helpful" buttons under the predict result bind ±1 to the
most recent `event_id`; no names/comments collected. Logged as
`monitor/last_feedback` + aggregated `monitor/feedback_*` counts. "No
feedback" = simply not clicking; invalid/absent events return a clear
message.

## 8. Privacy safeguards

- Logging disabled unless explicitly enabled per process.
- Only coarse bins/categories logged — never names, athlete codes, or
  free-text fields (enforced by construction + smoke test asserting the
  exact event key set).
- No credentials in code; env vars only; token never printed.
- Dashboard shows the logging status line so behavior is visible.

## 9. Tests

`python -m app.smoke_test` — **all pass**, including new checks 51–55:
disabled default, anonymous event schema (exact keys, no PII fields),
binning edges, model id/threshold correctness, latency > 0, invalid input
not logged, feedback association/validation, `_ml_predict_ui` 3-output
contract, WAND-init-failure → "unavailable" + prediction still works,
unchanged `_ml_predict` HTML output.

## 10. Files changed

- `notebooks/06_wandb_experiments.ipynb` — new §11 learning curves (executed,
  outputs embedded), conclusions renumbered to §12.
- `app/monitoring.py` — **new**.
- `app/dashboard.py` — monitoring status UI + feedback buttons +
  `_ml_predict_core`/`_ml_predict_ui`/`_ml_feedback`.
- `app/smoke_test.py` — checks 51–55.
- `reports/wandb_experiment_report.md`, `reports/wandb_final_audit.md`,
  `reports/dashboard_data_dictionary.md` — updated.
- `reports/figures/fig_learning_curves.png` — new figure.

## 11. Remaining limitations

- Monitoring is session-scoped: each app launch with logging enabled
  creates a new `live_inference_v1` run; there is no long-term central
  store beyond W&B run history.
- Distribution "monitoring" is descriptive; formal drift detection would
  need a reference distribution + statistical test (future work).
- Feedback binds to the latest event only (single-user assumption).
- Registry verified via API on this account; re-verify in the W&B UI if the
  backend changes.
- The one demo event in `v19osj07` is real logged data (Biles profile,
  p=0.925) — kept deliberately as a monitoring demonstration.
