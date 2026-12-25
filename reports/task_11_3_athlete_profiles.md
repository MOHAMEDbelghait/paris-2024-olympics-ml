# Task 11.3 — Athlete Profiles

## Features implemented

- **Athlete search** — textbox + Search button/Enter; case-insensitive partial
  match over `name` and `name_tv` (natural-order names like "Simone BILES"),
  restricted to the globally filtered athlete pool, capped at 50 results with
  the true match count shown.
- **Selection dropdown** — labels `NAME — COUNTRY [code]`, values = unique
  `athletes.code`; duplicate names are unambiguous.
- **Profile card** — initials avatar (no photos exist in the dataset; noted
  on the card), name, country/NOC, gender, disciplines, height, weight, age at
  Paris 2024 (+ birth date), medalist status with medal types, coach text.
- **Age analysis** — violin + box plots by gender over the filtered pool.
- **Gender distribution** — bar chart with counts and percentages.
- All components respond to the three global filters; clearing filters resets
  search, selection, profile, and charts.

## Profile field coverage (athletes.parquet, n=11,113)

| Field | Coverage | Display rule |
|---|---|---|
| name / country / gender / birth_date / age | 100% | always shown |
| disciplines | ~100% (JSON list) | comma-joined |
| height | 5,078 (45.7%) | else "Not available in source data" |
| weight | 316 (2.8%) | else "Not available in source data" — never imputed |
| coach (free text) | 8,222 (74%) | HTML-stripped; else "Coach information unavailable" |
| medalist status | via medallists join (100% code coverage) | badge + medal types |

## Coach relationship findings

`athletes.coach` is free text, not a foreign key. `coaches.parquet` cannot be
reliably joined per-athlete (only `teams.coaches_codes` exists, linking
athletes→coaches through team events and mostly empty). **Decision:** display
the athlete's own `coach` profile text verbatim (cleaned); never infer a coach
from country or sport. Documented in `dashboard_data_dictionary.md`.

## Search behavior

- Query matches `name` ("SURNAME Given") and `name_tv` ("Given SURNAME") so both
  "biles" and "simone biles" work.
- Operates on `athlete_pool()` = athletes passing country/sport/medal-type
  filters; empty filters = all 11,113.
- Max 50 results displayed; note reports e.g. "312 matches — showing the first
  50". No matches → explicit empty message.
- On global-filter change the match list refreshes; the selected athlete is
  kept only if still eligible, otherwise the selection and profile reset.

## Age and gender methodology

- Age = `age_years`, verified identical to `(2024-07-26 − birth_date)/365.25`
  for every athlete (reference date `OLYMPIC_REF_DATE`).
- Violin/box plots group by `gender`; missing ages dropped with counts
  disclosed in the note. Real outliers preserved (min 12.0, max 69.7).
- Medal-type filter restricts the analyzed population to athletes with matching
  medallists records — stated under the charts.
- Gender chart uses `athletes.gender` (Male 5,658 / Female 5,455 = 50.9%/49.1%
  unfiltered); `medallists.gender` uses the same categories — no hidden
  mixed/other categories exist in this dataset.

## Filter behavior

Same three global components; country=NOC code, sport=discipline label,
medal type=Gold/Silver/Bronze. Empty = all. All Athlete-tab outputs
(search pool, stats, profile eligibility) derive from `athlete_mask` —
consistent with Overview KPIs.

## Test results (`python -m app.smoke_test` — all passing)

- Search: full name, partial, case-insensitive, natural-order name, 50-cap,
  empty query/results.
- Duplicate names exist and are disambiguated by `code` (codes unique).
- Profile: retrieval by code, NaN height/weight handling, medalist status per
  Task 6 definition (incl. squad-only flag), non-medalist → empty types.
- Age: `age_years` == days-since-2024-07-26/365.25 (max diff <0.15y); outlier
  bounds preserved.
- Gender totals: Male 5,658 + Female 5,455 = 11,113.
- Filters: FRA→601 athletes, Judo→378; search respects pool; refresh drops
  ineligible selection; `_update_all` returns all 15 outputs; `_clear`
  resets everything (19 outputs). All Task 11.1/11.2 assertions still pass.

## Known limitations

- Coach is free text (formats vary: "Personal:/National:/father"); displayed
  as-is, not normalized.
- ~2.8% weight / ~46% height coverage — most profiles show "Not available".
- No athlete photos in the dataset — initials avatar only.
- Search is substring-based (no fuzzy matching); >50 matches truncated by
  design with the true count disclosed.
- `athletes.coach` coverage is 74%; the remaining 26% show "unavailable".

## Files

- Modified: `app/data.py` (athlete pool/search/profile/stats), `app/charts.py`
  (violin, box, gender bar), `app/dashboard.py` (tab + wiring + CSS),
  `app/smoke_test.py` (tests 15–25, updated clear tests),
  `reports/dashboard_data_dictionary.md`
- Created: `reports/task_11_3_athlete_profiles.md`
- No new dependencies.

## Launch

```powershell
.\.venv\Scripts\python.exe app.py
```
→ http://127.0.0.1:7860 — "Athlete Profiles" tab.
