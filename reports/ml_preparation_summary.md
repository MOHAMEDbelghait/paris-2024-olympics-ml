# ML Data Preparation Summary

## Target
- Definition: **Option A** — athlete appears anywhere in `medallists.csv` (includes 47 team-event squad-member rows).
- Positives: **2,054** (18.5%) | Negatives: **9,059**
- Alternative Option B (`is_medallist=True`) would give 2,013 positives; the 41 athletes only in ambiguous rows are the difference. Sensitivity check recommended at training time.

## Features
- Set A (Basic): age_years, height, gender, country_code, primary_discipline, function, height_missing, age_outlier
- Set B (Extended): age_years, height, n_events, gender, country_code, primary_discipline, function, height_missing, age_outlier, n_events_missing
- Excluded: weight (~97% missing), coach/bio fields (free text/sparse), all medal/result/schedule columns (leakage).

## Missing-value treatment
- height: kept as NaN + `height_missing` flag; median imputation inside pipeline (train-fitted).
- n_events: kept as NaN + `n_events_missing` flag.
- No rows dropped; no values invented.

## Split
- Stratified random 80/20, random_state=42. Train 8,890 / test 2,223.
- Train positives 1,643 (18.5%) | test positives 411 (18.5%)
- Limitation: same-NOC athletes appear in both splits (group leakage). GroupKFold by country_code documented as stricter alternative.

## Leakage prevention
- ColumnTransformer fitted on train only; test data only `.transform()`ed.
- No outcome-derived features. `n_events` flagged as borderline (opportunity proxy).
- Fitted preprocessors are NOT persisted; rebuilt inside a Pipeline at training time.

## Remaining concerns
- Single Games edition: no temporal validation possible.
- 18.5% positive rate → use PR-AUC / F1, not accuracy.
- 9 disciplines have <10 positives.
- age_outlier flags (56 rows incl. plausible youth/veterans) retained and documented.
