# EDA Summary — Paris 2024 Olympic Games

Generated from `notebooks/01_data_exploration.ipynb` (executed, outputs embedded).

## Dataset at a glance

| Table | Rows | Notes |
|---|---|---|
| athletes | 11,113 | PK `code` (unique); 38 cols incl. derived `age_years` |
| medallists | 2,315 | per-athlete medal rows; 100% join to athletes |
| medals | 1,044 | event-level medal awards (incl. team entries) |
| medals_total | 92 | country standings |
| nocs | 224 | country lookup (incl. defunct NOCs) |
| events | 329 | 45 sports catalog |
| schedules | 3,887 | deduplicated; 2024-07-24 → 08-11 |
| venues | 35 | venue catalog, no coordinates |
| teams / coaches | 1,698 / 974 | squads & staff |
| results | 21,316 | 46 per-sport files concatenated |

## Key findings

- **Participation:** 206 NOCs, near gender-balanced athletes (M 5,658 / F 5,455). Athletics is the largest discipline (2,018 athletes).
- **Ages:** mean 27.0, median 26.5, range 12–70. 199 athletes under 18 (legitimate youth competitors), 76 over 45 (veterans). **One derived age of 12 flagged as suspect — kept, not corrected.**
- **Anthropometrics:** height valid for 45.7% (mean 179 cm); **weight valid for only 2.8% — effectively unusable**. Coverage is strongly sport-dependent (e.g., team sports ~0%, racket/target sports ~100%).
- **Standings:** USA 126, CHN 91, GBR 65, FRA 64, AUS 53. `medals.csv` gender codes include M/W/**X (mixed)**/O.
- **Medal rate patterns:** peaks at ages 25–30 (~20%); varies by discipline (3x3 Basketball 38.5% down to Golf 5.0% — squad-size driven). Medalists' median height 180 cm vs 178 cm non-medalists (weak signal).

## Data-quality issues (documented, not silently fixed)

1. `medals.csv` 1,044 rows vs `medals_total.csv` sum 1,043 → isolated to **one row**: Indonesia women's singles badminton bronze (Gregoria Tunjung, 2024-08-04) has `medal_code = NaN`; `medals_total` counts it, `medal_code`-keyed joins don't.
2. `medallists.csv`: **47 rows with `is_medallist=False` but a medal_type** — all in team events (equestrian teams, relays, team sprints). All 47 athlete codes appear in `teams.csv` rosters → they are **team-event squad members**, not individual medalists. 41 athletes are *only* present via these rows.
3. `athletes.country` vs `nationality` differ in 189 rows (NOC vs citizenship).
4. `events.event` not unique (288/329) — key on (sport, event).
5. Schedule venue names match `venues.csv` only ~48%; `venue_code` has no counterpart — mapping table needed.
6. `schedules_preliminary.csv`: 292 duplicate rows (kept).
7. No continent, coordinates, or photos in source data.

## ML feasibility — Athlete Medal Prediction: FEASIBLE with caveats

- **Labels:** all 11,113 athletes can be labeled; 2,054 medalists → **18.5% positive** (any medallists row) or 18.1% (`is_medallist=True` only). Label definition is an open decision (47 team-squad athletes affected).
- **Features (pre-competition):** age, gender, NOC, discipline, n_events entered, function, height + missingness flags. Weight dropped.
- **Leakage risks:** medals/medallists/results must be excluded; `events`/`n_events` is borderline (entered events known pre-Games but correlates with opportunity).
- **Limits:** single edition → no temporal split; use GroupKFold by NOC + stratified holdout; 9 disciplines have <10 positives; evaluate with PR-AUC/F1, not accuracy.

## Unresolved decisions

1. Label: "any medallists row" (2,054) vs "is_medallist=True" (2,013) — the 47 ambiguous rows cover 41 distinct athletes.
2. Whether entered-event counts are acceptable features.
3. Age-12 outlier handling.
4. Venue-code mapping table; continent/geo/photo external data still needed for dashboard tabs.
