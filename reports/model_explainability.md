# Model Explainability — Athlete Medal Prediction

## Feature importance (Feature Set B, grouped by original feature)

### RandomForest built-in
- country_code: 0.3928
- primary_discipline: 0.2389
- age_years: 0.1890
- height: 0.0712
- gender: 0.0490
- n_events: 0.0407
- height_missing: 0.0117
- function: 0.0057
- age_outlier: 0.0009
- n_events_missing: 0.0002

### LogisticRegression mean |coef|
- country_code: 0.597
- n_events: 0.583
- primary_discipline: 0.527
- n_events_missing: 0.196
- height_missing: 0.173
- function: 0.163
- gender: 0.163
- height: 0.076
- age_outlier: 0.063
- age_years: 0.019

### Permutation importance (PR-AUC drop on test)
- country_code: 0.5121
- primary_discipline: 0.4148
- gender: 0.1291
- n_events: 0.0912
- height: 0.0216
- height_missing: 0.0186
- age_years: 0.0172
- n_events_missing: 0.0001
- function: 0.0000
- age_outlier: -0.0007


## Set A vs B (n_events)
- LogisticRegression set A: PR-AUC 0.386, F1 0.458
- RandomForest set A: PR-AUC 0.716, F1 0.662
- LogisticRegression set B: PR-AUC 0.420, F1 0.477
- RandomForest set B: PR-AUC 0.746, F1 0.679


## Threshold analysis
- Chosen on train out-of-fold F1 (never on test).
- LogisticRegression default_0.5 (t=0.5): P=0.351 R=0.745 F1=0.477
- LogisticRegression chosen (t=0.55): P=0.372 R=0.676 F1=0.480
- DecisionTree default_0.5 (t=0.5): P=0.500 R=0.426 F1=0.460
- DecisionTree chosen (t=0.5): P=0.500 R=0.426 F1=0.460
- RandomForest default_0.5 (t=0.5): P=0.809 R=0.589 F1=0.682
- RandomForest chosen (t=0.4): P=0.740 R=0.630 F1=0.681


## Country generalization (GroupKFold by country_code)
- RandomForest with country: PR-AUC 0.212±0.027, F1 0.011±0.008
- RandomForest without country: PR-AUC 0.212±0.024, F1 0.200±0.017
- LogisticRegression with country: PR-AUC 0.240±0.038, F1 0.083±0.025
- LogisticRegression without country: PR-AUC 0.246±0.032, F1 0.342±0.039


## Random test split reference (with/without country)
- RandomForest with country: PR-AUC 0.746
- RandomForest without country: PR-AUC 0.231
- LogisticRegression with country: PR-AUC 0.420
- LogisticRegression without country: PR-AUC 0.309

## Recommendation
RandomForest for known-country profiling; LogisticRegression for robust unseen-country generalization. Single-edition data — no claims about future Olympics.
