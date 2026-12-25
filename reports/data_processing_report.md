# Data Processing Report

Generated: 2026-12-23T08:14:43.960525+00:00

## What was cleaned / transformed

- **athletes.csv**: height/weight `0.0` -> missing; `birth_date` parsed to datetime; `age_years` derived vs 2024-07-26 (opening ceremony); `disciplines`/`events` parsed from stringified lists; ID columns -> string.
- **medallists.csv / medals.csv**: codes -> string; dates parsed; `medal_code` -> nullable Int64. `is_medallist` flag left untouched.
- **teams.csv / coaches.csv / nocs.csv**: codes -> string; coach birth_date parsed.
- **schedules.csv**: 8 exact duplicate rows removed; start/end dates parsed (tz-aware UTC+02:00).
- **schedules_preliminary.csv**: UTC dates parsed.
- **venues.csv**: `sports` parsed from stringified list; dates parsed.
- **results/*.csv**: concatenated into one table with `sport` column from filename; codes kept as strings.

## What was excluded and why

- No rows were dropped except exact schedule duplicates.
- Sparse bio fields (ritual, hero, influence, ...) were kept as-is; they are not suitable as ML features but may enrich profiles.
- Raw CSVs were never modified.

## Per-table cleaning stats

| table | stats |
|---|---|
| athletes | `{'height_zero_to_na': 6032, 'weight_zero_to_na': 10792, 'birth_date_unparsed': 0, 'disciplines_parse_failures': 3, 'events_parse_failures': 3}` |
| coaches | `{'birth_date_unparsed': 38}` |
| teams | `{}` |
| events | `{}` |
| medals | `{'medal_date_unparsed': 0}` |
| medallists | `{'medal_date_unparsed': 0}` |
| medals_total | `{}` |
| nocs | `{}` |
| schedules | `{'duplicates_removed': 8, 'start_date_unparsed': 0, 'end_date_unparsed': 2, 'status_counts': {'FINISHED': 3824, 'CANCELLED': 62, 'SCHEDULED': 1}}` |
| schedules_preliminary | `{'date_start_unparsed': 0}` |
| venues | `{'sports_parse_failures': 0, 'dates_unparsed': 1}` |
| results | `{}` |

## Remaining data-quality limitations

See `data_validation.md` warnings section for the full list. Key items:

- `athletes.weight` ~97% missing; `height` ~54% missing.
- `athletes.country` vs `nationality` differ in ~189 rows.
- `medallists.is_medallist=False` rows still carry medal_type (team members) - semantics unresolved.
- No continent, coordinates, or athlete photos in source data.
- `schedules.venue` names don't perfectly match `venues.csv` names.

## Dataset readiness

**Ready for dashboard development:** athletes, medallists, medals, medals_total, nocs, events, schedules, venues, teams, coaches.

**Suitable for future ML (Candidate A - medal prediction):** athletes + medallists (labels). Features: age, gender, NOC, sport/discipline, height (+missingness indicators).

**Weak for ML:** results/*.csv (different ID system), weight column.