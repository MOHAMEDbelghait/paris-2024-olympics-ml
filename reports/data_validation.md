# Data Validation Report

Generated: 2026-12-23T08:14:43.960525+00:00

## Table summary

| table | rows | cols | duplicates |
|---|---|---|---|
| athletes | 11113 | 38 | 0 |
| coaches | 974 | 13 | 0 |
| teams | 1698 | 16 | 0 |
| events | 329 | 5 | 0 |
| medals | 1044 | 14 | 0 |
| medallists | 2315 | 23 | 0 |
| medals_total | 92 | 7 | 0 |
| nocs | 224 | 5 | 0 |
| schedules | 3887 | 18 | 0 |
| schedules_preliminary | 2298 | 20 | 292 |
| venues | 35 | 8 | 0 |
| results | 21316 | 25 | 0 |

## Primary-key uniqueness

| key | rows | unique | is_unique |
|---|---|---|---|
| athletes.code | 11113 | 11113 | True |
| coaches.code | 974 | 974 | True |
| teams.code | 1698 | 1698 | True |
| events.event | 329 | 288 | False |
| nocs.code | 224 | 224 | True |

## Foreign-key / relationship checks

| relationship | child_rows | matched | match_% | unmatched_examples |
|---|---|---|---|---|
| athletes.country_code -> nocs.code | 11113 | 11113 | 100.0 | [] |
| medallists.code_athlete -> athletes.code | 2315 | 2315 | 100.0 | [] |
| medallists.code_team -> teams.code | 1555 | 1555 | 100.0 | [] |
| medals.country_code -> nocs.code | 1044 | 1044 | 100.0 | [] |
| medals_total.country_code -> nocs.code | 92 | 92 | 100.0 | [] |
| schedules.venue -> venues.venue (by name) | 3885 | 1846 | 47.52 | ['South Paris Arena 6', 'Chateauroux Shooting Ctr', 'La Chapelle Arena', 'Nautical St - Flat water', 'South Paris Arena 1', 'Champ-de-Mars Arena', 'Roland-Garros Stadium', 'Nautical St - White water'] |
| medals.code -> athletes.code OR teams.code (polymorphic) | 1044 | 1044 | 100.0 | [] |

## Warnings & unresolved issues

### athletes.country vs athletes.nationality

189 rows differ (NOC vs citizenship). Both columns retained; 'country' = NOC representation.

### medals.csv vs medals_total.csv

medals.csv rows=1044 (by type: {'Bronze Medal': 385, 'Silver Medal': 330, 'Gold Medal': 329}); medals_total sums to 1043. Delta=1 (known: 1 row has null medal_code; verify medal_type coverage).

### medallists.is_medallist semantics

47 rows have is_medallist=False yet a non-null medal_type (e.g. ['Eventing Team', 'Jumping Team', '4 x 400m Relay Mixed']). Likely team-event members; flag semantics UNRESOLVED - do not silently treat as non-medalists.

Affected events: ['Eventing Team', 'Jumping Team', '4 x 400m Relay Mixed', 'Dressage Team', "Women's Team Sprint", "Men's Team Sprint", 'Team', "Men's Team Pursuit", "Women's Team Pursuit", "Men's 4 x 100m Relay", "Women's 4 x 100m Relay", 'Men', "Men's 4 x 400m Relay", "Women's 4 x 400m Relay"]

### schedules.venue vs venues.csv

40 unique venue names in schedules; 35 in venues.csv; 17 schedule venue names do not exactly match venues.csv names (examples: ['BMX Stadium', 'Champ-de-Mars Arena', 'Chateauroux Shooting Ctr', 'La Chapelle Arena', 'La Concorde 1']). schedules also carries venue_code (40 unique codes e.g. ['ALX', 'AQC', 'BCY', 'BOR', 'CDM']) which has NO direct counterpart column in venues.csv - needs a mapping table.

### anthropometric coverage

height valid 45.7%, weight valid 2.8% of athletes. Weight is effectively unusable as a feature.

### events.event uniqueness

events.csv 'event' column has 288 unique values over 329 rows - same event name appears under multiple sport tags. Use (sport, event) as key.

### schedules_preliminary duplicates

292 duplicate rows detected (kept as-is; only schedules.csv was deduplicated per spec).

### athlete age outliers

Minimum derived age is 12.0 years - likely a data-entry error in birth_date. Not corrected (raw data preserved); flag for review before ML use.

### results participant IDs

results/*.csv participant_code uses slug IDs (e.g. 'ATHX4X400M--GBR01'), NOT athletes.code. Only participant_name + participant_country_code can weakly link back to athletes.

## Missing values >= 1%

### athletes
- `height`: 54.3%
- `weight`: 97.2%
- `birth_place`: 21.5%
- `birth_country`: 14.7%
- `residence_place`: 38.8%
- `residence_country`: 25.4%
- `nickname`: 73.3%
- `hobbies`: 62.1%
- `occupation`: 13.8%
- `education`: 50.2%
- `family`: 50.0%
- `lang`: 4.6%
- `coach`: 26.0%
- `reason`: 47.4%
- `hero`: 70.2%
- `influence`: 80.6%
- `philosophy`: 75.0%
- `sporting_relatives`: 77.3%
- `ritual`: 92.3%
- `other_sports`: 90.5%

### coaches
- `events`: 57.1%
- `birth_date`: 3.9%
- `birth_date_dt`: 3.9%

### teams
- `events`: 18.9%
- `coaches`: 85.5%
- `coaches_codes`: 85.5%
- `num_coaches`: 85.5%

### medallists
- `team`: 32.8%
- `team_gender`: 32.8%
- `code_team`: 32.8%

### schedules
- `url`: 2.0%

### schedules_preliminary
- `start_text`: 99.9%
- `medal`: 78.7%
- `venue_code`: 3.6%
- `venue_code_other`: 96.4%
- `discription_other`: 96.4%
- `team_1_code`: 90.8%
- `team_1`: 90.8%
- `team_2_code`: 90.8%
- `team_2`: 90.8%

### venues
- `date_start`: 2.9%
- `date_end`: 2.9%
- `date_start_dt`: 2.9%
- `date_end_dt`: 2.9%

### results
- `venue`: 3.3%
- `result`: 4.9%
- `result_type`: 5.5%
- `result_WLT`: 72.3%
- `start_order`: 34.1%
- `rank`: 32.6%
- `qualification_mark`: 85.0%
- `bib`: 55.6%
- `result_diff`: 78.4%
- `result_IRM`: 97.6%
