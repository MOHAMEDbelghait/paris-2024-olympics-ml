# Model Comparison — Athlete Medal Prediction (Paris 2024)

Target: `won_medal` (Option A — any medallists row). 2,054 positives / 9,059 negatives (18.5%).
Split: stratified 80/20, random_state=42 → train 8,890 / test 2,223.

## Test-set results (all 6 combinations)

| model | features | accuracy | precision | recall | F1 | ROC-AUC | PR-AUC | train PR-AUC |
|---|---|---|---|---|---|---|---|---|
| RandomForest | A | 0.890 | 0.764 | 0.584 | 0.662 | 0.869 | 0.716 | 0.999 |
| DecisionTree | A | 0.809 | 0.482 | 0.426 | 0.452 | 0.735 | 0.419 | 0.490 |
| LogisticRegression | A | 0.683 | 0.335 | 0.725 | 0.458 | 0.764 | 0.386 | 0.386 |
| RandomForest | B | 0.898 | 0.811 | 0.584 | 0.679 | 0.879 | 0.746 | 1.000 |
| DecisionTree | B | 0.815 | 0.500 | 0.426 | 0.460 | 0.743 | 0.420 | 0.527 |
| LogisticRegression | B | 0.698 | 0.351 | 0.745 | 0.477 | 0.776 | 0.420 | 0.417 |


## Feature sets
- Mean test PR-AUC — A: 0.507 | B: 0.529 → selected **B**.

## Overfitting (train vs test PR-AUC gap)
- RandomForest set A: gap = 0.283
- DecisionTree set A: gap = 0.071
- LogisticRegression set A: gap = 0.000
- RandomForest set B: gap = 0.253
- DecisionTree set B: gap = 0.107
- LogisticRegression set B: gap = -0.003


## Country-grouped validation (GroupKFold, 5 folds, grouped by country_code, feature set B)

| model | PR-AUC mean±std | F1 mean±std |
|---|---|---|
| DecisionTree | 0.221 ± 0.029 | 0.163 ± 0.110 |
| LogisticRegression | 0.240 ± 0.043 | 0.083 ± 0.028 |
| RandomForest | 0.212 ± 0.031 | 0.011 ± 0.009 |


## Sensitivity — Option B target (is_medallist=True)

| model | PR-AUC | F1 |
|---|---|---|
| RandomForest | 0.742 | 0.677 |
| LogisticRegression | 0.408 | 0.467 |
| DecisionTree | 0.396 | 0.423 |


## Recommendation
- Best on test PR-AUC: **RandomForest** (set B, PR-AUC 0.746, F1 0.679).
- Final selection rationale is documented in the notebook conclusions.

## Limitations
- Single Games edition (Paris 2024) — no evidence about future editions.
- Random split shares NOCs between train/test; GroupKFold results are the stricter check.
- 18.5% positive rate; accuracy is not a reliable selection metric.
