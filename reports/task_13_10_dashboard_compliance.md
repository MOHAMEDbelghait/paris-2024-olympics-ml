# Task 13.10 — Dashboard Compliance Audit & UI Corrections

Date: 2026-12-31. Audited `app/dashboard.py`, `app/charts.py`, `app/data.py`,
`app/models.py`, `app/experiments.py`, `app/monitoring.py` against the
original assignment requirements. Two genuine gaps found and fixed; everything
else verified compliant.

## Changes made

1. **Medal Type filter: Dropdown → `gr.CheckboxGroup`** (`app/dashboard.py`).
   Assignment requires checkboxes; Country/NOC and Sport remain multiselect
   Dropdowns. Value semantics unchanged (list of "Gold"/"Silver"/"Bronze",
   empty = all), so all masks, `_clear`, and callbacks work identically.
2. **Treemap extended to 4 levels** (`app/charts.py::continent_treemap`):
   Continent → Country → Sport → **Medal** (692 medal leaves, 1,279 nodes
   unfiltered). Previously stopped at Sport; medal-type comparison was only
   in the separate bars chart. Title updated accordingly.

No ML code, datasets, notebooks, or experiment results were touched.

## Requirements table

| # | Original requirement | Implemented | Verification | Status | Limitation |
|---|---|---|---|---|---|
| 1 | Country/NOC multiselect | `gr.Dropdown(multiselect=True)`, (label, code) pairs | smoke tests 7–14, live France demo | ✅ | — |
| 2 | Sport multiselect | `gr.Dropdown(multiselect=True)`, 45 labels | smoke tests | ✅ | athlete→sport via discipline sets |
| 3 | Medal Type **checkboxes** | `gr.CheckboxGroup` (was Dropdown — fixed) | smoke test 56 + mask tests | ✅ fixed | — |
| 4 | Filters combine; all outputs update; clear resets; empty = all | single `update()` handler + `_clear` | smoke tests incl. clear→defaults | ✅ | Events KPI ignores country/medal (no attribution); standings ignore sport — disclosed on-screen |
| 5 | Athlete/Country/Sport/Medal/Event KPIs | 5 KPI cards | smoke test counts (11,113 etc.) | ✅ | — |
| 6 | Medal distribution donut | award-level `medals.parquet` | smoke test (FRA=64: 16/26/22) | ✅ | shows 1,044 award records vs 1,043 standings — documented |
| 7 | Interactive Top-10 standings | `medals_total.parquet`, stacked G/S/B, re-ranks by medal filter | smoke tests | ✅ | no sport granularity (disclosed) |
| 8 | Geographic medal map | Plotly `scattergeo` choropleth, ISO-3, no API token | smoke tests 7–13 | ✅ | AIN/EOR excluded from polygons, noted on-screen |
| 9 | Continent→Country→Sport→Medal hierarchy | treemap now 4 levels (fixed) | smoke test 57 | ✅ fixed | — |
| 10 | Grouped medal comparisons | continent × medal-type bars | smoke tests | ✅ | — |
| 11 | 1,044 vs 1,043 distinction | donut vs standings sources + notes | data dictionary | ✅ | — |
| 12 | Athlete search full/partial, case-insensitive | `search_athletes`, ≤50 hits | smoke tests | ✅ | — |
| 13 | Unique athlete selection | by `athletes.code`, dropdown | smoke tests | ✅ | 10 duplicate names handled by code |
| 14 | Profile: name, NOC, height, weight, coach, disciplines, age, medal info | profile card | smoke tests | ✅ | height ~46% missing, weight ~97% missing → "not available", never imputed; no coach join exists (free text shown) |
| 15 | Age violin + box, gender distribution | plots over filtered pool | smoke tests | ✅ | — |
| 16 | Initials avatar (no photos) | avatar + explicit note | UI | ✅ | dataset has no photos |
| 17 | Sessions/day timeline, Gantt, venue map | Plotly timeline/timeline/map | smoke tests | ✅ | Gantt capped >400 sessions w/ notice |
| 18 | Date/status/venue local filters + sport | 4 local controls | smoke tests | ✅ | country/medal N/A — stated on-screen |
| 19 | scatter mapbox vs scattergeo | **scattergeo kept** — interactive, no token/API key, renders offline | n/a | ✅ decision documented | scattergeo is less "mapbox-style" but fully meets interactivity |
| 20 | OSM attribution + approximate venues disclosed | on-tab note + hover flags | UI + data dict | ✅ | — |
| 21 | ML: both models load, selection, form, prob/threshold/class, global explainability | classification section | smoke tests 35–44, 53–55 | ✅ | probabilities uncalibrated (stated) |
| 22 | ML: clustering 3 profiles, PCA, silhouette, limitations | saved-results section | smoke tests 45–46 | ✅ | static snapshot, filters N/A (stated) |
| 23 | ML: regression 4-model compare, actual-vs-pred, residuals, importance, CV methodology | saved-results section | smoke tests 47–50 | ✅ | static snapshot; descriptive CV note shown |
| 24 | W&B: learning curves, registry, opt-in logging, latency, distributions, feedback, offline-safe | Task 13.9 implementation | smoke tests 51–55 + live run v19osj07 | ✅ | session-scoped runs; descriptive monitoring only |

## Verification run

`python -m app.smoke_test` → **all pass** (now incl. checks 56–57).
`build_dashboard()` constructs cleanly; `_clear` returns `[]` for the
checkbox group (verified).

## Remaining deviations (honest)

- Venue map uses `scattergeo`, not Mapbox — deliberate: no API token needed,
  works offline, fully interactive. Documented per task allowance.
- ML clustering/regression sections are static saved results (no live
  refiltering) — by design, stated on-screen.
- Medal-type checkbox group shows short names; underlying values unchanged.
