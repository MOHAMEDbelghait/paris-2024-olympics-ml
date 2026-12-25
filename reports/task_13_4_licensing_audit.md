# Task 13.4 — Third-Party Data Licensing & Attribution Audit

Date: 2026-12-25. All changes are **working-tree modifications for review** —
commit `f469db6` untouched, no remote, no push, no deploy.

## 1. Third-party sources inventory

| Source | Files | Verified license |
|---|---|---|
| Kaggle — "Paris 2024 Olympic Summer Games" by **piterfm** | `data/raw/*.csv` (gitignored), derivatives in `data/processed/*.parquet` (committed) | **CC BY-NC-SA 4.0** — verified via Kaggle API `licenseName` field |
| IOC Olympic Data Feed (ODF) Common Codes | `data/external/{noc,country,continent}_reference.html` (verbatim copies); derived `noc_continent.csv`, `noc_iso3.csv` | ODF License Agreement — redistribution of Documents permitted only with COPYRIGHT + IOC references + license terms on all copies; no fee; no IOC trademark use |
| OpenStreetMap via Nominatim | 32 of 35 rows in `venue_coordinates.csv`; `_geocode_raw.json` | **ODbL 1.0** — "© OpenStreetMap contributors" attribution required |
| Wikipedia / Wikidata | 3 venue rows (Aquatics Centre, Vélodrome Saint-Quentin-en-Yvelines, Nautical Station) | Wikidata **CC0**; Wikipedia text **CC BY-SA** |
| `country_converter` package output | `noc_iso3.csv` | package's own license; only factual mappings redistributed |

## 2. Verified obligations

- **Kaggle CC BY-NC-SA 4.0:** attribution (author/title/link/license); **non-commercial only**; **share-alike** — `data/processed/` derivatives must carry the same license family. University project = non-commercial ✅.
- **ODF:** the three `*_reference.html` files are verbatim IOC Documents. The ODF license requires copyright + IOC reference + terms **on all copies** — the downloaded pages contain **no embedded license text**, so this was a genuine gap.
- **OSM/ODbL:** attribution "© OpenStreetMap contributors" must be visible — was missing from the dashboard UI.

## 3. Unverified / residual questions

- Kaggle license verified via authoritative API metadata, not the rendered
  dataset page — recommended a human glance at the page pre-publish.
- Whether CC BY-NC-SA share-alike extends to `data/processed/` is interpreted
  conservatively (marked as derivatives under the same license); fallback =
  gitignore `data/processed/` + rebuild instructions if doubt remains.
- The 3 Wikipedia/Wikidata venue rows: facts/coordinates are low-risk, but
  attribution is now given regardless.

## 4. Changes made (working tree, uncommitted)

1. **`DATA_SOURCES_AND_LICENSES.md`** (new, project root) — full per-source
   license breakdown, obligations, redistribution table, caveats.
2. **`README.md`** — dataset attribution (piterfm + CC BY-NC-SA 4.0), new
   "Licensing & attribution" section linking the new file.
3. **`data/external/{noc,country,continent}_reference.html`** — prepended an
   HTML comment with source URL, `COPYRIGHT IOC`, ODF license pointer, and
   reference to `DATA_SOURCES_AND_LICENSES.md` (content otherwise untouched).
4. **`app/dashboard.py`** — Competition Arena tab now displays OSM/ODbL +
   Wikipedia/Wikidata attribution under the venue map.
5. Smoke tests re-run: **all pass**.

## 5. Redistribution verdict per category

| Category | Public OK? | Basis |
|---|---|---|
| Original code/notebooks/reports | ✅ | author's work |
| `data/processed/` | ✅ non-commercial | CC BY-NC-SA 4.0 derivatives, attributed |
| `data/raw/` | not committed | re-download from Kaggle |
| ODF reference HTML | ✅ with notices | now carry copyright/license comments |
| Venue coordinates | ✅ | OSM © + ODbL, Wiki/Wikidata attribution in UI + docs |
| Derived NOC mappings | ✅ | factual mappings, provenance documented |

## 6. Remaining blockers

- **None technical.** Before publishing: (a) review/commit these working-tree
  changes; (b) optional human check of the Kaggle dataset page license;
  (c) confirm comfort that `data/processed/` redistribution under
  CC BY-NC-SA 4.0 is acceptable (fallback documented in the licenses file).
