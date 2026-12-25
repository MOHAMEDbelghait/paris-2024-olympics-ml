# Task 12.3 — ML Dashboard Integration Report

## What was built

The **Machine Learning** tab now contains three nested sections (Gradio 6.34
`gr.Tabs` inside the tab item):

1. **Athlete Classification** — the pre-existing interactive interface,
   preserved verbatim (Model A RF+country @0.40, Model B LogReg @0.50, form,
   probability/threshold output, global feature relevance, verified metrics,
   W&B link, limitation notices).
2. **Athlete Clustering** — saved Notebook 07 results.
3. **Country Medal Regression** — saved Notebook 08 (206-NOC corrected) results.

No top-level tab was added; Overview, Global & Continental, Athlete Profiles
and Competition Arena are untouched.

## Files

- **Created:** `app/experiments.py` (artifact loader/cache), `reports/task_12_3_ml_dashboard_integration.md`
- **Modified:** `app/charts.py` (+6 figure builders), `app/dashboard.py` (ML tab restructure + 9 helper functions + 2 event handlers), `app/smoke_test.py` (+6 test groups, checks 45–50), `reports/dashboard_data_dictionary.md`

## Clustering section (static saved results)

- Overview markdown generated from `athlete_cluster_metrics.json`: approach B
  (age+height+gender), n=5,078 (~45.7% coverage disclosed), K-Means K=3,
  seed 42, silhouette 0.335, PCA variance 88.7%, cluster sizes.
- Saved `fig_cluster_pca.png` shown via `gr.Image` with the required PCA
  caveat; silhouette-by-K chart (K-Means + Agglomerative Ward) shows why K=3
  was chosen over K=2's degenerate split.
- Cluster comparison chart (size / age+height / %female+medal%) plus a
  cluster-size bar; dropdown selector renders a per-cluster profile card
  (age, height, gender, medalist % labelled descriptive, top disciplines).
- Limitations block: 54% excluded for missing height, gender/stature
  dominance, statistical groups not official categories.

## Regression section (static saved results)

- Overview markdown: 206 NOCs (92 positive + 114 zero), target Σ=1,043,
  feature list, split/CV description.
- Metrics table built live from JSONs: test MAE/RMSE/R² for all four models
  **plus** pooled out-of-fold CV R² — the CV column header and note
  explicitly state the calculation method; the log1p model's CV is
  back-transformed (`expm1`) so everything is on the original medal scale.
- Model dropdown drives actual-vs-predicted and residual charts from
  `country_regression_predictions.csv` (no refitting). Static model
  comparison chart (R²/MAE/RMSE panels) and RF feature-importance chart from
  the saved CSVs; standardised LR coefficients shown as a table.
- Feature-interpretation note (n_events≈0.26, n_female≈0.22, n_athletes≈0.19,
  associations not causation) and the required same-edition limitation notice.

## Loading & filters

`app/experiments.py` lazy-loads each artifact once per process. Missing files
yield an explicit "unavailable — re-run the notebook" notice (verified by
test). Global filters do **not** affect clustering/regression sections —
stated on-screen; classification behaves exactly as before.

## Tests

`python -m app.smoke_test` — **all pass**, including pre-existing checks for
every tab. New checks 45–50 cover: cluster IDs/sizes (Σ=5,078, K=3),
silhouette values vs saved JSON, PNG validity, profile-card contents, all
four regression models, 168 prediction rows, top feature = n_events
(0.258), CV labelling ("out-of-fold", "expm1"), missing-artifact error
states, and all new chart builders.

## Known limitations

- Clustering/regression sections are static snapshots of notebook outputs —
  by design (no retraining in the dashboard).
- PCA figure is a saved PNG (no PCA coordinates were exported, so the scatter
  cannot be rebuilt interactively).
- Regression metrics table shows pooled CV R² only; per-fold variance is
  described in text, not plotted.
- Nested tabs verified in served config; visual check recommended in browser.

## Launch

 `.\.venv\Scripts\python.exe app.py` → http://127.0.0.1:7860 → "Machine Learning" tab.
