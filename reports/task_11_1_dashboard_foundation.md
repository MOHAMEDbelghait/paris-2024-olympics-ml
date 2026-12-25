# Task 11.1 — Gradio Dashboard Foundation + Overview Tab

## 1. Files created / modified

**Created**
- `app.py` — entry point (`demo.launch()` on 127.0.0.1:7860)
- `app/__init__.py`
- `app/data.py` — parquet loading (cached), athlete discipline→sport parsing, all filter masks
- `app/charts.py` — Plotly donut + stacked standings builders
- `app/dashboard.py` — Blocks layout, global filters, KPI cards, 5 tabs
- `app/smoke_test.py` — automated smoke test (no server needed)
- `reports/dashboard_data_dictionary.md` — every KPI/chart source, join key, counting method, limitations
- `reports/task_11_1_dashboard_foundation.md` — this report

**Modified**
- `README.md` — dashboard run instructions, updated layout comments
- `requirements.txt` — added `gradio==6.34.0`

No notebooks, model artifacts, or source datasets were modified.

## 2. Dependencies

- `gradio==6.34.0` installed in `.venv` only (pulls fastapi/uvicorn/gradio-client etc. automatically). `plotly==7.2.0` was already present.
- Global Python untouched.

## 3. Structure & features

```
app.py                  # entry point
app/
  data.py               # data loading + reusable filter masks
  charts.py             # Plotly figure builders
  dashboard.py          # UI: filters, KPI cards, tabs
  smoke_test.py         # python -m app.smoke_test
```

Five tabs: **Overview & KPIs** (implemented) + Global & Continental, Athlete Profiles, Competition Arena & Schedule, Machine Learning (honest placeholders, no fake content).

## 4. KPI & chart methods (summary — full detail in data dictionary)

| Output | Source | Method |
|---|---|---|
| Total athletes | athletes.parquet | row count (unique `code`) |
| Countries/NOCs | athletes.parquet | `country_code.nunique()` |
| Sports | athletes.parquet | union of discipline-derived sport sets (45 labels) |
| Medal records | medallists.parquet | row count — athlete-level, incl. 47 team-squad rows |
| Events | events.parquet | distinct `(sport, event)` = 329 |
| Donut | medals.parquet | award-level counts by medal_type (1,044; the documented 1,044-vs-1,043 discrepancy preserved, not hidden) |
| Top-10 | medals_total.parquet | official NOC standings, stacked G/S/B, ranked by Total or selected medal columns |

Key correctness decisions: award-level `medals.csv` for the donut (no per-member team inflation); `medals_total` for standings (NOC-level, counted once per country); `country_code` always used for country filtering (never mixes `country`/`nationality`); sport filter uses athletes' discipline sets and `medallists.discipline` (verified identical 45-label space as `events.sport`).

## 5. Global filters

Three multi-select dropdowns (Country/NOC as label→code pairs, Sport, Medal type) + Clear-filters button. Empty = all. Every Overview output recomputes on change via one shared `update()`; masks live in `app/data.py` so later tabs reuse them. Documented non-applicability: Events ignores country/medal filters; standings ignore sport (note shown dynamically).

## 6. Tests performed

- `python -m app.smoke_test` — **all passed**: full counts (11,113 / 2,315 / 329), France=601 athletes & donut sum=64 (16G/26S/22B — matches reality), Athletics=2,018, Judo+Gold=27, impossible filter→0 without crash, clear→defaults.
- Server: starts clean on `.venv` (Gradio 6.34 API adjustments made: `placeholder` removed, theme/css moved to `launch()`).
- Live API verification (`/gradio_api/call/update`): `FRA` → 601 athletes/187 medal records/64 donut; `Judo`+`Gold,Silver` → 49 athletes/17 NOCs/56 records; empty-result case returns graceful "no data" figures.
- Source data and `models/*.joblib` untouched (read-only parquet access).

## 7. Known limitations

- "Medal records" KPI (2,315 athlete-level) intentionally differs from donut (1,044 award-level) — explained in UI subtitles + dictionary.
- Standings can't be sport-filtered (no column) — disclosed via on-screen note.
- Medal-type filter on athlete KPIs means "athletes who won ≥1 selected medal type" (any sport), documented.
- `medals.csv` 1-null-`medal_code` row kept as-is (Bronze counted in donut; absent from official standings).
- Browser-tab automation unavailable this session; verification done via direct function tests + live Gradio API calls + HTTP 200. Visual check recommended via the running preview.

## 8. Launch

```powershell
.\.venv\Scripts\python.exe app.py
```

→ http://127.0.0.1:7860 (currently running in this session).
