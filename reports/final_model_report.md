# Final Model Report — Athlete Medal Prediction

Generated: 2026-12-23T09:50:17.186024+00:00

## Models

| | Model A | Model B |
|---|---|---|
| Algorithm | RandomForestClassifier | LogisticRegression |
| Features | Set B (10, incl. country_code) | Set B minus country_code (9) |
| Intended use | Known-country profiling | Unseen-country generalization |
| Threshold (OOF-F1) | 0.4 | 0.5 |

## Test-set metrics (OOF-chosen threshold)

| model | accuracy | precision | recall | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| Model A (RF) | 0.891 | 0.740 | 0.630 | 0.681 | 0.879 | 0.746 |
| Model B (LogReg) | 0.602 | 0.279 | 0.730 | 0.404 | 0.677 | 0.309 |

## Country-grouped validation (GroupKFold by country_code)

| model | PR-AUC mean±std | F1 mean±std |
|---|---|---|
| ModelA_RF_known_country | 0.212 ± 0.027 | 0.011 ± 0.008 |
| ModelB_LogReg_unseen_country | 0.246 ± 0.032 | 0.342 ± 0.039 |


## Artifacts
- `models/random_forest_known_country.joblib`
- `models/logistic_regression_unseen_country.joblib`
- `models/model_metadata.json`

## Limitations
- Single Games edition (Paris 2024) — no evidence about future Olympics.
- Model A memorizes NOCs seen in training; Model B generalizes better to unseen NOCs but with lower overall accuracy.
- 18.5% positive class — PR-AUC/F1 are the meaningful metrics, not accuracy.
- Weight excluded (~97% missing); height imputed with train median inside pipeline.
- 47 team-event squad-member rows counted as medalists (Option A label).


Model B's grouped validation shows better generalization to unseen NOCs *within Paris 2024* — it is NOT evidence of predicting future Olympic editions.
