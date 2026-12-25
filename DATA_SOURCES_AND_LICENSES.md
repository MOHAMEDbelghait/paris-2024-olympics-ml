# Data Sources & Licenses

This project combines **original work** (code, notebooks, reports, dashboard)
with **third-party data** under several distinct licenses. This file separates
them — no single license covers everything.

## 1. Original work (this repository's code & documentation)

`app/`, `src/`, `notebooks/`, `reports/` (except quoted data), `README.md`,
`requirements.txt`, and this file are original academic work created for this
project. No license file is asserted over them; all rights reserved to the
author unless stated otherwise.

## 2. Kaggle dataset — Paris 2024 Olympic Summer Games

- **Source:** <https://www.kaggle.com/datasets/piterfm/paris-2024-olympic-summer-games>
  (author: **piterfm**; verified via Kaggle API `licenseName`)
- **License:** **CC BY-NC-SA 4.0** (verified 2026-12-25 via
  `kaggle.com/api/v1/datasets/view/...` → `"licenseName": "CC BY-NC-SA 4.0"`)
- **Obligations:** attribution (author, title, link, license); **non-commercial
  use only**; **share-alike** — derivative works must be distributed under the
  same or a compatible license.
- **In this repo:**
  - `data/raw/` — original CSVs — **NOT committed** (gitignored). Re-download
    from Kaggle to reproduce the pipeline.
  - `data/processed/*.parquet` — **committed derived tables** → distributed
    under **CC BY-NC-SA 4.0** (share-alike applies to these derivatives).
    This project is a non-commercial university exercise, satisfying NC.
- **Action if commercial use is ever intended:** the processed data cannot be
  redistributed commercially under this license — re-derive from raw with
  permission or exclude `data/processed/` and document the pipeline instead.

## 3. Olympic Data Feed (ODF) reference documents — IOC copyright

- **Source:** <https://odf.olympictech.org/> — ODF Common Codes reference
  pages (NOC, Country, Continent codes).
- **License:** ODF License Agreement (IOC, Switzerland-governed). Copies of
  the Documents may be distributed **only** with the COPYRIGHT notice, IOC
  references, and the license terms included on **all copies**; no fee may be
  charged; the IOC name/trademarks may not be used except as reproduced in the
  documents.
- **In this repo:** `data/external/{noc,country,continent}_reference.html` —
  verbatim IOC reference pages. Each file now carries an HTML comment with
  the source URL, `COPYRIGHT IOC`, and a pointer to this file (added
  2026-12-25; the pages themselves contain no embedded license text).
- **Derived files:** `noc_continent.csv` and `noc_iso3.csv` are *derived
  mappings* (continent assignments hand-built from the ODF continent codes;
  ISO3 via `country_converter`). They are factual code mappings, not copies of
  the Documents — still attributed to ODF here for provenance.
- **Trademark note:** the dashboard uses "Paris 2024 Olympics" descriptively;
  no IOC branding is reproduced.

## 4. Geographic reference data — OpenStreetMap / Wikipedia / Wikidata

`data/external/venue_coordinates.csv` (35 Paris venues):

- **32 venues** — coordinates from **OpenStreetMap via Nominatim**
  (one-time lookups at build time; static file, no live API dependency).
  - License: **ODbL 1.0** — requires attribution "© OpenStreetMap
    contributors" and notice that data is available under ODbL.
  - Attribution is shown in the dashboard (Competition Arena tab) and here.
- **3 venues** — from **Wikipedia / Wikidata** lookups (e.g. Aquatics Centre,
  Vélodrome Saint-Quentin-en-Yvelines, Nautical Station).
  - Wikidata data: **CC0**; Wikipedia text: **CC BY-SA** — attributed here.
- `data/external/_geocode_raw.json` — raw geocoder responses kept for
  provenance (contains OSM result payloads → same ODbL attribution).
- `country_converter==1.4` (IOC→ISO3 mapping used to build `noc_iso3.csv`) is
  a Python package with its own license; only its *output mappings* are
  redistributed here.

## 5. Redistribution summary

| Category | Public redistribution OK? | Condition |
|---|---|---|
| Original code/notebooks/reports | Yes (author's work) | — |
| `data/processed/` (Kaggle derivatives) | Yes — **non-commercial only** | CC BY-NC-SA 4.0 attribution + share-alike |
| `data/raw/` (original Kaggle CSVs) | Not committed | Re-download from Kaggle |
| `data/external/*_reference.html` (IOC docs) | Permitted-use copies | Copyright + IOC reference + license terms accompany copies |
| `venue_coordinates.csv` / `_geocode_raw.json` | Yes | OSM: © OpenStreetMap contributors (ODbL); Wiki/Wikidata attribution |
| `noc_continent.csv`, `noc_iso3.csv` | Yes (derived factual mappings) | ODF provenance noted |

## 6. Remaining caveats

- The Kaggle dataset page license was verified via the Kaggle API
  (`licenseName`), not the rendered page — the value is authoritative API
  metadata, but a human glance at the dataset page before publishing is
  recommended.
- CC BY-NC-SA's share-alike clause arguably extends to `data/processed/`;
  we satisfy it by marking those tables as CC BY-NC-SA 4.0 derivatives. If
  the author prefers, `data/processed/` can instead be gitignored with
  pipeline-rebuild instructions — a fallback if any license doubt remains.
