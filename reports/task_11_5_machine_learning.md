# Task 11.5 — Machine Learning Dashboard Tab

## Models loaded and selection

| | Model A | Model B |
|---|---|---|
| File | `models/random_forest_known_country.joblib` (96 MB) | `models/logistic_regression_unseen_country.joblib` |
| Algorithm | RandomForest, 200 trees, `balanced_subsample` | LogisticRegression, `balanced` |
| Features | 10 — incl. `country_code` | 9 — excludes `country_code` |
| Threshold | 0.40 | 0.50 |

Both are sklearn `Pipeline`s (ColumnTransformer → model), lazy-loaded once and
cached (`app/models.py`). The user picks explicitly via dropdown — no silent
switching. Model A's country dropdown hides automatically for Model B.

Plain-language explanation shown on the tab: A exploits country-specific
patterns (better random-test PR-AUC 0.746 but NOC-grouped only 0.212 — it
memorizes seen NOCs); B drops country for country-independent profiling
(random PR-AUC 0.309, grouped 0.246 — more robust but weaker). Neither is
validated on a future Games.

## Prediction inputs and outputs

Form fields replicate `ml_dataset.parquet` engineering exactly:
`age_years` (+ derived `age_outlier` = <15 or >50), `height` (+ `height_missing`
flag when empty — never imputed for display), `gender`, `country_code` (A only),
`primary_discipline` (45 verified labels), `function` (Athlete/Alternate
Athlete), `n_events` (+ `n_events_missing`). Validation: age 5–100, height
100–230 cm, events integer 1–15; clear inline errors otherwise. Unknown
categories pass through `handle_unknown='ignore'` safely.

Result card shows: predicted class (Medalist/Non-medalist), medalist
probability %, threshold, probability-vs-threshold comparison, target
definition (medallists.csv Option A incl. squad members), and the required
limitation notice — "estimated … in the Paris 2024 training context", not a
guaranteed chance, not calibrated confidence.

## Explainability

Global feature relevance chart (top 15 expanded names): RandomForest impurity
importance for A; signed logistic coefficients for B (verified: country/NOC
columns and `age_years` dominate A; discipline coefficients dominate B).
Explicitly labeled **global** — no per-prediction importance computed.
No SHAP or new dependencies added.

## Evaluation metrics displayed

Rendered live from `models/model_metadata.json` — random-test P/R/F1/ROC-AUC/
PR-AUC plus NOC-grouped PR-AUC for both models, with the class-imbalance (18.5%
positives) explanation and the generalization gap made visible.

## W&B integration

Static project link only; no API key required; no user input logged to W&B.
Artifacts were uploaded in Task 10; registry membership stated as **unverified**
per the audit — not claimed.

## Classification-only scope

The project has exactly two classification models (verified in metadata +
notebooks). No regression/clustering experiment exists; the tab documents this
rather than fabricating results.

## Tests (`python -m app.smoke_test` — all passing)

Checks 35–44: artifact loading, feature-set difference (country only),
category alignment with dashboard filters (45 disciplines, 206 NOCs, 2 genders,
2 functions), valid predictions in [0,1] with correct threshold logic,
missing height/events flags, unknown NOC+discipline safety, `age_outlier`
rule, six invalid-input error paths, `_ml_predict` HTML output incl. Model-A
country requirement, importance charts for both models + visibility toggling,
and metadata metric verification. All prior tab tests still pass.

## Known limitations

- Probabilities are uncalibrated ranking scores, not win chances.
- Model A degrades sharply on unseen NOCs (grouped PR-AUC 0.212).
- Form is a what-if profiler, not linked to real athlete records.
- LR can produce extreme probabilities for out-of-distribution inputs.
- Single Games edition — no temporal validation possible.

## Files

- Created: `app/models.py`, `reports/task_11_5_machine_learning.md`
- Modified: `app/dashboard.py` (tab + wiring), `app/charts.py`
  (`feature_relevance`), `app/smoke_test.py` (tests 35–44),
  `reports/dashboard_data_dictionary.md`
- No new dependencies, no model/data changes.

## Launch

```powershell
.\.venv\Scripts\python.exe app.py
```
→ http://127.0.0.1:7860 — "Machine Learning" tab.
