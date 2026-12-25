# Task 11.4 — Competition Arena & Schedule

## What was implemented

The "Competition Arena & Schedule" tab now has:

- **Local filters** — date range (From/To, default full Games 2024-07-24 →
  2024-08-11), status (All/FINISHED/CANCELLED/SCHEDULED), venue (All + 35
  canonical venues). All wired into the single global update handler.
- **Sessions-per-day timeline** — stacked bars by status; cancelled sessions
  shown in red, distinct from finished/scheduled.
- **Session Gantt** — `px.timeline` (venue × time, colored by status); renders
  only when ≤400 sessions, otherwise shows a "narrow your filters" notice.
- **Venue map** — `scattergeo` (no tiles, no API key): all 35 Games venues,
  marker size ∝ filtered session count, hover shows venue, session count,
  sports, Games window, and approximation notes.
- **Schedule table** — `gr.Dataframe` with Date/Start/End/Sport/Event/Phase/
  Gender/Venue/Status, capped at 500 rows with true total disclosed.
- On-screen notes state that sessions ≠ unique events and that country/medal
  filters don't apply.

## Schedule data facts (verified against processed files)

- `schedules.parquet`: **3,887 rows, 0 duplicates** (the previously cited
  3,895/8-dup figures don't match the processed file). Status: FINISHED 3,824,
  CANCELLED 62, SCHEDULED 1.
- `schedules_preliminary.parquet` is a different team-match table — kept
  separate, **not displayed**.
- 2 sessions have no venue = Opening/Closing ceremonies.
- `events.parquet` (329 distinct events) is referenced in notes only — sessions
  and events are never conflated.

## Venue coordinates

`data/external/venue_coordinates.csv` — **all 35 venues mapped**:

- 31 via OpenStreetMap/Nominatim (one-time lookups at build time, static file —
  no runtime geocoding dependency)
- 4 via Wikipedia/Wikidata: Aquatics Centre (Saint-Denis Olympic Swimming
  Stadium — *not* Bercy; corrected during verification), SQY Velodrome,
  Vaires-sur-Marne nautical base (Île de loisirs de Vaires-Torcy), BMX (shared
  SQY cycling complex)
- **0 unmatched schedule venues** — the explicit alias table resolves all 39
  coded schedule venue strings to the 35 canonical names.
- 10 venues flagged `approximate` (temporary venues inside esplanades/site
  centroids: La Concorde arenas, Eiffel Tower Stadium, Paris Expo arenas,
  Invalides, Trocadéro, Champ de Mars Arena, Le Bourget, BMX) — disclosed in
  the CSV `note` column and map hover text.

## Filter behavior

- **Global Sport** applies (`schedules.discipline` uses the same 45 labels;
  ceremony rows never match a sport selection).
- **Global Country/NOC and Medal type do NOT apply** — sessions have no nation
  or medal attribution; stated explicitly on-screen rather than faked.
- Local date/status/venue filters combine with the sport filter; empty venue
  selection = all venues; date range defaults to the full Games.

## Tests (`python -m app.smoke_test` — all passing)

New checks 26–34 cover: schedule columns/row counts, timestamp parsing,
date/sport/status/venue filtering, cancelled sessions, null-venue ceremonies,
0-duplicate verification, coordinate validity + full 35-venue coverage,
alias mapping, unmatched-venue reporting, map generation (35 points), capped
table, and empty-result edge. All prior Overview/Global/Athlete assertions
still pass (updated `_clear` signature: 8 inputs → 28 outputs).

## Known limitations

- Gantt auto-hides above 400 sessions (readability guard).
- 10 venue coordinates are landmark/site centroids, not surveyed venue
  positions — flagged per-venue; sufficient for a regional overview map.
- `Hôtel de Ville` has coordinates but zero sessions (unused by the schedule).
- Schedule table capped at 500 rows (full set downloadable only via the
  underlying parquet).
- `schedules_preliminary.parquet` retained but not visualized (different
  granularity: team-match schedule vs confirmed sessions).

## Files

- Created: `data/external/venue_coordinates.csv`, `reports/task_11_4_competition_arena.md`
- Modified: `app/data.py` (schedules/venues/aliases/filters), `app/charts.py`
  (timeline, Gantt, venue map), `app/dashboard.py` (tab + wiring),
  `app/smoke_test.py` (tests 26–34 + updated clear), `reports/dashboard_data_dictionary.md`
- No new dependencies (`px.timeline` is part of plotly).

## Launch

```powershell
.\.venv\Scripts\python.exe app.py
```
→ http://127.0.0.1:7860 — "Competition Arena & Schedule" tab.
