# Task 11.2 — Global & Continental Analytics

## Geographic reference data

- **Primary source:** official Olympic Data Feed NOC/Country references —
  `https://odf.olympictech.org/2024-Paris/codes/HTML/og_cc/NOC.htm` and `Country.htm`,
  downloaded to `data/external/` (raw HTML preserved) on **2026-12-23**.
- **Continent table:** `data/external/noc_continent.csv` — 224 NOC rows parsed from
  NOC.htm: `noc_code, country_code, country_name, continent_code, continent_name,
  participation`. Five continents per the ODF: Africa, Asia, **Americas** (the ODF
  uses a single `AME` code — deliberately not split into North/South), Europe,
  Oceania.
- **ISO-3 table:** `data/external/noc_iso3.csv` — `country_converter` (`src='IOC'`,
  `to='ISO3'`) applied to the **206 NOC codes present in `athletes.parquet`**.

## Mapping coverage and exceptions

- **Continents:** all medal-winning NOCs resolve to an official continent —
  **0 unclassified award records** (unfiltered totals: Europe 454, Asia 256,
  Americas 221, Oceania 74, Africa 39 = 1,044).
- **Map polygons (ISO-3):** 204/206 medal-relevant NOCs map to a unique ISO-3;
  **no duplicate ISO-3 collisions**. Sanity-checked: FRA→FRA, USA→USA, SUI→CHE,
  TPE→TWN, CHI→CHL, GER→DEU.
- **Unmapped NOCs (kept in continental totals, excluded from the country map):**
  - `AIN` — Individual Neutral Athletes — 5 awards — non-geographic entry
  - `EOR` — Refugee Olympic Team — 1 award — non-geographic team
  - The dashboard shows a note listing them whenever they appear in the filtered set.
- 18 further ODF NOCs lack ISO-3 rows but never appear in `medals.parquet`,
  so no medal record is dropped or misrepresented.

## Charts implemented (all award-level, `medals.parquet` + geo join)

1. **World choropleth** — ISO-3 countries colored by medal-award count;
   natural-earth projection, no tile service or API key; hover shows country,
   NOC, continent, award count; empty-state figure when filters match nothing.
2. **Continent → Country → Sport treemap** — drill-down hierarchy built with
   explicit ids/labels/parents (`branchvalues='total'`); every level shows the
   filtered award count.
3. **Continents × medal-type grouped bar chart** — Gold/Silver/Bronze awards per
   continent, continents sorted by total awards descending; deselected medal
   types produce no bar.

## Filter behavior

The tab reuses the **same global filter components** (Country/NOC, Sport,
Medal type) — no duplicated filters. `data.continent_awards()` applies the same
mask logic as `medals_mask`, so **all three filters work on all three charts**
(country→`country_code`, sport→`sport`/discipline label, medal type→`medal_type`).
Unlike the Overview standings chart, there is no granularity limitation here.

## Validation (app/smoke_test.py — all passing)

- Unfiltered continental aggregation = 1,044 = `medals.parquet` row count; every
  record classified (no `Unclassified`).
- Polygon-mapped awards + unmapped-polygon awards = 1,044 (nothing dropped).
- Gold-filtered continental total = filtered `medals.parquet` count.
- `_global()` responds correctly: France+Judo+Gold → 2 awards (Europe only);
  impossible filter (`XXX`) → empty state, no crash.
- `_clear()` still restores all 11 outputs (3 filters + 4 Overview + 4 Global).
- Geo reference: 224 unique NOC→continent rows; medal-relevant NOCs have exactly
  2 ISO-3 gaps (AIN, EOR) and zero ISO-3 duplicates.

## Known limitations

- `AIN`/`EOR` (6 awards) appear in continent bars/treemap but cannot be drawn as
  country polygons — disclosed on-screen.
- Map colors aggregate by ISO-3; NOC→ISO3 is 1:1 for all medal-winning NOCs, so
  no aggregation ambiguity arises in this dataset.
- Country labels on the map come from `medals.country_long` for consistency with
  the rest of the dashboard (not the ODF country names).
- `medals_total.parquet` is intentionally not used on this tab (no sport column);
  all counts are award-level `medals.parquet`, consistent with the Overview donut.

## Files

- Modified: `app/data.py` (geo layer), `app/charts.py` (3 figures),
  `app/dashboard.py` (tab wiring), `app/smoke_test.py` (8 new checks),
  `requirements.txt`, `reports/dashboard_data_dictionary.md`
- Created: `data/external/{NOC.htm,Country.htm,noc_continent.csv,noc_iso3.csv}`,
  `reports/task_11_2_global_continental.md`
- Dependencies added: `lxml==6.2.1`, `country_converter==1.4`

## Launch

```powershell
.\.venv\Scripts\python.exe app.py
```
→ http://127.0.0.1:7860 — "Global & Continental" tab.
