# ML Data Dictionary — Athlete Medal Prediction

Dataset: `data/processed/ml_dataset.parquet` (11,113 rows, one per athlete)
Target: `won_medal` — 1 if athlete appears anywhere in medallists.csv (Option A), else 0.
Positives: 2,054 (18.5%) | Negatives: 9,059

## Columns

| column | type | description |
|---|---|---|
| code | str | athlete PK (joins to medallists.code_athlete) |
| name | str | athlete name |
| gender | str | Male / Female |
| country_code | str | NOC code (e.g. FRA) |
| country | str | NOC short name |
| nationality | str | citizenship (differs from NOC in ~189 rows) |
| age_years | float | age on 2024-07-26 |
| age_outlier | int | 1 if age<15 or >50 (56 rows flagged; plausible youth/veteran Olympians - kept unmodified) |
| height | float | cm; NaN = not reported (0.0 already converted upstream) |
| height_missing | int | 1 if height is NaN |
| primary_discipline | str | first listed discipline (45 unique) |
| n_disciplines | int | number of disciplines listed |
| n_events | float | number of entered events; NaN = not reported |
| n_events_missing | int | 1 if n_events is NaN |
| function | str | Athlete / Alternate Athlete |
| won_medal | int | **TARGET** |

## Feature sets

- **A (Basic):** age_years, gender, country_code, primary_discipline, function, height, height_missing, age_outlier
- **B (Extended):** A + n_events, n_events_missing

Encoding (one-hot/target) and median imputation are applied inside the model pipeline, fitted on train only.
