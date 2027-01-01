# Dashboard Data Dictionary — Task 11.1

Defines every KPI and chart on the **Overview & KPIs** tab: source table, columns, join/filter keys, counting method, and limitations. All data comes from `data/processed/*.parquet` (read-only).

## Global filters

| Filter | Backing column(s) | Notes |
|---|---|---|
| Country / NOC | `athletes.country_code`, `medallists.country_code`, `medals.country_code`, `medals_total.country_code` | Canonical 3-letter NOC codes. `country`/`nationality` are display-only; the 189 rows where they disagree are never mixed — filtering always uses `country_code` (the NOC). |
| Sport | `athletes.disciplines` (JSON list → set), `medallists.discipline`, `medals.discipline`, `events.sport` | The dataset's 45 "sport" labels are discipline-level (e.g. `Cycling Road`, `3x3 Basketball`) and are identical across `events.sport`, `medallists.discipline`, and `athletes.disciplines`. |
| Medal type | `medallists.medal_type`, `medals.medal_type` | **CheckboxGroup** (Task 13.10 — assignment requires checkboxes; was a multiselect Dropdown). Stored as `Gold Medal` / `Silver Medal` / `Bronze Medal`; UI shows short names. Empty selection = all types. |

Empty selection = no filtering (all values). "Clear filters" resets all three.

## KPIs

| KPI | Source | Counting method | Filter support |
|---|---|---|---|
| Total athletes | `athletes.parquet` | `len(df)` — unique `code` (one row per athlete profile) | country ✓, sport ✓ (athlete's discipline set ∩ selection), medal type ✓ (athlete has ≥1 `medallists.code_athlete` row of selected type — joins 100% to `athletes.code`) |
| Countries / NOCs | `athletes.parquet` | `country_code.nunique()` of filtered athletes | inherits athlete filters |
| Sports | `athletes.parquet` | size of union of athletes' discipline-derived sport sets | inherits athlete filters |
| Medal records | `medallists.parquet` | `len(df)` — **athlete-level rows (2,315 unfiltered)**, includes the 47 `is_medallist=False` team-squad rows | all three filters apply directly |
| Events | `events.parquet` | `drop_duplicates(['sport','event'])` → **329** | **sport only** — the table has no country or medal attribution; other filters intentionally ignored |

## Charts

### Medal distribution (donut)
- **Source:** `medals.parquet` — **award-level records (1,044 unfiltered)**, NOT `medallists`.
- **Why:** `medals.csv` counts one row per medal award to a NOC/athlete record without inflating team events into per-member awards; `medallists` would count every squad member.
- **Known issue (not hidden):** `medals.csv` has **1,044 rows vs `medals_total` 1,043** — exactly one row (Indonesia women's singles badminton bronze, `medal_code = NaN`) is missing from the official standings. The donut therefore shows 1,044 records (Bronze 385); the standings chart shows the official 1,043. Both numbers are real; the discrepancy is documented, not corrected.
- **Filters:** all three apply (`country_code`, `discipline`→sport, `medal_type`).

### Top 10 medal standings (stacked bar)
- **Source:** `medals_total.parquet` — official NOC standings (92 rows; columns `Gold Medal`, `Silver Medal`, `Bronze Medal`, `Total`).
- **Counting:** NOC-level totals — team medals counted **once per country**, never per member.
- **Ranking:** by `Total`, or by the sum of selected medal-type columns when medal types are chosen.
- **Filters:** **country ✓; medal type ✓ (changes ranking columns); sport ✗** — `medals_total` has no sport column, so the sport filter cannot be applied. A note is displayed under the charts when a sport filter is active. No approximation is invented.

## Athlete → sport mapping detail

`athletes.disciplines` is a JSON-encoded list (e.g. `["Wrestling"]`). Each athlete maps to the **set** of sport labels across all their disciplines; an athlete matches the sport filter if the sets intersect. Athletes may appear under multiple sports. `athletes.events` (entered events) is **not** used for filtering — disciplines are the stable attribute.

## Known limitations

- "Medal records" (2,315) and the donut (1,044) measure different things by design — athlete-level participation vs award-level count.
- The 47 `is_medallist=False` rows are team-event squad members counted as medal records (Option A target definition, Task 6).
- Sport filter on athlete KPIs uses disciplines, not entered events — an athlete who *entered* an event in another sport but lists only one discipline won't match that sport.
- `medals_total` cannot be sport-filtered (no granularity); standings always reflect all sports for the selected countries.

---

# Task 11.2 — Global & Continental tab additions

## Geographic reference data

| File | Source | Accessed | Contents |
|---|---|---|---|
| `data/external/NOC.htm` | `https://odf.olympictech.org/2024-Paris/codes/HTML/og_cc/NOC.htm` (official Olympic Data Feed) | 2026-12-23 | NOC→country reference, continent code, participation status |
| `data/external/Country.htm` | `https://odf.olympictech.org/2024-Paris/codes/HTML/og_cc/Country.htm` | 2026-12-23 | country code → name reference |
| `data/external/noc_continent.csv` | parsed from NOC.htm + continent legend | 2026-12-23 | `noc_code, country_code, country_name, continent_code, continent_name, participation` — **224 NOC rows, 5 continents** (Africa/Asia/Americas/Europe/Oceania; the ODF groups both Americas as `AME` — intentionally NOT split) |
| `data/external/noc_iso3.csv` | `country_converter` (`src='IOC'`, `to='ISO3'`) | 2026-12-23 | `noc, iso3` for the **206 NOC codes present in athletes.parquet** |

## NOC → continent methodology

- `app/data.py::geo_map()` joins `noc_continent.csv` + `noc_iso3.csv` on NOC code.
- Continent comes **only** from the official ODF classification — no inferred or hand-assigned continents.
- Every medal-award NOC in `medals.parquet` resolves to a continent (0 unclassified records unfiltered).

## NOC → ISO-3 (map polygon) methodology

- `country_converter` converts IOC/NOC codes → ISO-3. Verified on known examples (FRA→FRA, USA→USA, SUI→CHE, TPE→TWN, CHI→CHL).
- **Coverage: 204/206 medal-relevant NOCs map to a unique ISO-3; zero duplicate ISO-3 collisions.**
- **Unmapped (kept in continental totals, excluded from the polygon map):**
  - `AIN` — Individual Neutral Athletes (5 awards) — non-geographic entry
  - `EOR` — Refugee Olympic Team (1 award) — non-geographic team
- 18 additional ODF NOCs have no ISO-3 row but never appear in `medals.parquet`, so nothing is dropped.
- The choropleth colors **ISO-3 countries** by award count; hover shows country name, NOC code, continent, and award count. A note under the charts lists polygon-less NOCs whenever they appear in the filtered set.

## Charts (all award-level, `medals.parquet` + geo join)

| Chart | Source | Method |
|---|---|---|
| World choropleth | `medals_geo()` (medals ⨝ geo) | groupby `iso3` → count awards → `go.Choropleth`, natural-earth projection, no tiles/API keys |
| Continent→Country→Sport→Medal treemap | same | explicit 4-level ids/labels/parents (`C::`/`K::`/`S::`/`M::`, Task 13.10 added the medal leaf level); `branchvalues='total'`; counts at every level = filtered award rows |
| Continents × medal-type bars | same | pivot continent × {Gold,Silver,Bronze}; continents sorted by total awards desc; deselected medal types produce no bar (filter applied upstream) |

`data.continent_awards(countries, sports, medal_types)` applies the same three global filters as `medals_mask` — all three filters work on all three charts (unlike Overview standings, there is no granularity limitation here).

## Counting definitions

- Every chart counts **one row per medal award** (`medals.parquet`, 1,044 unfiltered). Team members are never counted individually — the athlete-level `medallists`/`athletes` tables are not used on this tab.
- Continental and national totals are therefore consistent with the Overview donut (same source), and differ from `medals_total` only by the known 1,044-vs-1,043 discrepancy.
- `Unclassified` appears only if a future data change introduces a medal NOC missing from the ODF reference — currently unused.

## Known limitations

- `AIN`/`EOR` awards (6 total) appear in continent bars and treemap but not on the country map — disclosed via on-screen note.
- The choropleth aggregates by ISO-3; in this dataset the NOC→ISO3 mapping is 1:1 for medal-winning NOCs, so no aggregation ambiguity arises.
- Country labels on the map come from `medals.country_long` (dataset labels), not the ODF country names — consistent with the rest of the dashboard.

---

# Task 11.3 — Athlete Profiles tab additions

## Profile field sources (`athletes.parquet`, 11,113 rows)

| Field | Column | Handling |
|---|---|---|
| Name | `name` ("SURNAME Given") + `name_tv` (natural order, used for search) | display `name`; search matches both |
| Country/NOC | `country_code` (canonical), `country_long` (display) | `country`/`nationality` never mixed for filtering |
| Disciplines | `disciplines` (JSON list → 45 sport labels) | joined with ", " |
| Height | `height` (cm) | shown only when non-null; else "Not available in source data" (~46% missing) |
| Weight | `weight` (kg) | shown only when non-null; ~97% missing → almost always "Not available"; **never imputed** |
| Age | `age_years` | = `(2024-07-26 − birth_date_dt)/365.25`, verified identical for all 11,113 rows; reference date `OLYMPIC_REF_DATE = 2024-07-26` |
| Gender | `gender` | `Male`/`Female` only in this dataset; `Unknown` bucket used defensively if nulls appear |
| Coach | `coach` (free text, ~74% coverage) | HTML stripped (`<br>`→"; "); shown as "as listed in source profile". **Not** joined to `coaches.parquet` — see below |
| Medalist status | `medallists.code_athlete → athletes.code` (100% join coverage) | medalist = athlete appears in `medallists` (Task 6 definition, incl. the 47 `is_medallist=False` team-squad rows); medal types = unique `medallists.medal_type`; squad-only members are labeled |

## Athlete ID & coach join methodology

- **Athlete identity:** `athletes.code` — verified unique (11,113 codes = 11,113 rows). 10 duplicate *names* exist (e.g. two `WATANABE Yuta` in Japan); selection is always by `code`, never by name.
- **Coach:** `athletes.coach` is free text (`"Personal: X (CC). National: Y"`, occasionally `"father"`). `coaches.parquet` (974 rows) has **no athlete-level link** — the only structured link is `teams.coaches_codes`, which joins athletes to coaches *through team events*, not personal coaching, and is mostly empty for this purpose. Conclusion: **no reliable athlete→coach relational join exists**; the profile shows the source's own coach text when present, else "Coach information unavailable". No coach is ever inferred from country/sport.
- **Search:** case-insensitive substring over `name` + `name_tv`, restricted to the globally filtered athlete pool, capped at 50 results with the true match count reported.

## Age & gender chart methodology

- Population = `athlete_pool()` = athletes passing all three global filters (country/sport/medal-type, same `athlete_mask` as Overview KPIs).
- Age charts use `age_years` (all rows valid — `birth_date` 100% coverage); rows with missing age are dropped transparently and counted in the on-screen note.
- **Medal-type filter note:** it restricts the population to athletes with matching `medallists` records — stated explicitly under the charts.
- Outliers preserved and disclosed: youngest 12.0 (ZHENG Haohao, CHN artistic swimming), oldest 69.7 (HANNA Mary, AUS equestrian) — real source values.
- Gender chart = counts + percentages over the same filtered pool (`athletes.gender`); `medallists.gender` uses identical Male/Female categories (verified) but the athlete table is the correct denominator.

## Missing-data policy

Height/weight/coach/disciplines show "Not available in source data" (or "Coach information unavailable") — nothing is imputed or fabricated. No photographs exist in the dataset; profiles use an initials avatar with an explicit note.

---

# Task 11.4 — Competition Arena & Schedule tab additions

## Schedule source and counting

| Item | Value |
|---|---|
| Primary source | `schedules.parquet` — **3,887 competition sessions** (verified; the earlier "3,895 rows / 8 duplicates" figure does not match the processed file: **0 duplicate rows**) |
| Status counts (actual) | FINISHED 3,824 · CANCELLED 62 · SCHEDULED 1 |
| Preliminary schedules | `schedules_preliminary.parquet` (2,298 rows) is a **different, team-match-oriented table kept separate and NOT displayed** — confirmed schedule is the source of truth |
| Sessions vs events | Sessions are **not** unique events: `events.parquet` holds the 329 distinct `(sport, event)` pairs; one event has many sessions (heats/semis/finals). Never summed together. |
| Timestamps | `start_date_dt`/`end_date_dt` are tz-aware UTC+2, parsed upstream; `day` (YYYY-MM-DD) used for date-range filtering. 2 rows (ceremonies) have null `end_date_dt` → Gantt end falls back to start. No timestamp is invented. |
| Missing venues | Exactly 2 sessions have null `venue` — the Opening and Closing Ceremonies; shown as "Ceremony / no venue". |

## Venue mapping methodology

- `venues.parquet` (35 rows) has **no coordinates and no venue_code**; `schedules.venue_code` ↔ `schedules.venue` is 1:1 but does not join to `venues.parquet`.
- **Alias table** `app/data.SCHEDULE_VENUE_ALIASES` maps the 40 schedule venue strings (incl. `La Concorde 1–4`, `South Paris Arena 1/4/6`, `Nautical St - Flat/White water`, `BMX Stadium`, `National Velodrome`, etc.) to the 35 canonical venue names — explicit, inspected mapping, no fuzzy matching.
- **Result: 0 unmatched schedule venues.** All 39 coded schedule venues resolve to canonical names; 34 of 35 canonical venues appear in sessions (`Hôtel de Ville` has none).
- **Coordinates** in `data/external/venue_coordinates.csv`: all 35 venues mapped — 31 from OpenStreetMap via one-time Nominatim lookups, 4 from Wikipedia/Wikidata (Aquatics Centre=Saint-Denis Olympic Swimming Stadium, SQY Velodrome, Vaires-sur-Marne nautical base=Île de loisirs de Vaires-Torcy, plus BMX sharing the SQY cycling complex), remainder OSM. Per-venue `source` and `note` columns record provenance; 10 venues are flagged approximate (9 `landmark/site centroid` + 1 `shared cycling complex`) (temporary venues inside esplanades, e.g. La Concorde, Eiffel Tower Stadium, Paris Expo arenas) — disclosed in map hover text.
- No live geocoding dependency; the CSV is static project data.

## Which filters apply

| Component | Global sport | Global country | Global medal | Local date/status/venue |
|---|---|---|---|---|
| Sessions-per-day timeline | ✓ (`discipline`) | ✗ | ✗ | ✓ |
| Session Gantt | ✓ | ✗ | ✗ | ✓ |
| Venue map | ✓ (marker sizes) | ✗ | ✗ | ✓ |
| Schedule table | ✓ | ✗ | ✗ | ✓ |

Country/medal non-applicability is stated on-screen — sessions carry no nation
or medal attribution, so no approximation is invented. The global **Sport**
filter works because `schedules.discipline` uses the same 45 labels as
`events.sport` (plus the 2 ceremony pseudo-disciplines, which simply never
match a sport selection).

## Visualizations

- **Sessions per day** — stacked bars by status (FINISHED/CANCELLED/SCHEDULED,
distinct colors); always readable.
- **Session Gantt** — `px.timeline`, y=canonical venue, colored by status;
  rendered only when ≤400 filtered sessions, otherwise a guidance notice.
- **Venue map** — `scattergeo` (no tiles/API key), all 35 venues always shown,
  marker size ∝ filtered session count, hover = venue/sessions/sports/window/
approximation note.
- **Schedule table** — `gr.Dataframe`, 9 columns, capped at 500 rows with the
  true total disclosed.

---

# Task 11.5 — Machine Learning tab additions

## Model artifacts (read-only, never retrained)

| Key | File | Algorithm | Features | Threshold |
|---|---|---|---|---|
| `a` | `models/random_forest_known_country.joblib` | RandomForestClassifier (200 trees, balanced_subsample) | 10 incl. `country_code` | 0.40 |
| `b` | `models/logistic_regression_unseen_country.joblib` | LogisticRegression (balanced) | 9, no `country_code` | 0.50 |

Both are sklearn `Pipeline`s: `ColumnTransformer` (median-impute + StandardScaler
on numerics; `OneHotEncoder(handle_unknown='ignore')` on categoricals) → model.
Feature engineering replicates `ml_dataset.parquet` (notebook 02):
`height_missing` = height is NaN; `age_outlier` = age<15 or >50;
`n_events_missing` = n_events is NaN. Height is never imputed for display —
the pipeline's train-fitted median handles it internally only.

## Prediction inputs (`app/models.py`)

| Form field | Feature(s) produced | Validation |
|---|---|---|
| Age (required) | `age_years`, `age_outlier` | 5–100, error otherwise |
| Height (optional) | `height`, `height_missing` | 100–230 cm if given |
| Gender | `gender` | Male/Female dropdown |
| Country/NOC | `country_code` | **Model A only** — hidden & not required for B; required for A |
| Primary discipline | `primary_discipline` | 45 sport labels (verified = ml_dataset categories) |
| Function | `function` | Athlete / Alternate Athlete |
| Events entered (optional) | `n_events`, `n_events_missing` | integer 1–15 if given |

Unknown categories (e.g. NOC `ZZZ`, unseen discipline) are handled by
`handle_unknown='ignore'` — verified in tests. Output: medalist probability,
decision vs threshold, predicted class — labeled "estimated medalist
probability in the Paris 2024 training context", never "calibrated confidence".

## Explainability

- **RandomForest:** impurity-based `feature_importances_` (global).
- **LogisticRegression:** signed `coef_` (global; + = higher medalist odds).
- Chart shows top-15 expanded feature names; explicitly labeled **global**
  relevance — no per-prediction importance is computed (avoids misleading
  single-sample explanations).

## Evaluation metrics displayed

Pulled live from `models/model_metadata.json` (verified values):

- Model A test: P 0.740, R 0.630, F1 0.681, ROC-AUC 0.879, PR-AUC 0.746;
  NOC-grouped PR-AUC 0.212 ± 0.027
- Model B test: P 0.279, R 0.730, F1 0.404, ROC-AUC 0.677, PR-AUC 0.309;
  NOC-grouped PR-AUC 0.246 ± 0.032
- Class imbalance (18.5% positives) → PR-AUC/F1 emphasized; the random-vs-grouped
  gap is shown deliberately (generalization limitation).

## W&B integration

Static link to the project dashboard only; no API key needed, no inference
data logged. Model files were uploaded as W&B artifacts; **registry
membership remains unverified** per `reports/wandb_final_audit.md`.

## Scope note

The tab now presents **three** completed experiments: athlete medalist
classification (interactive), athlete profile clustering and country medal
regression (saved notebook results — see Task 12.3 section below).

---

# Task 12.3 — ML tab: clustering & regression sections

The Machine Learning tab contains three nested sections. The first
(Athlete Classification) is unchanged and fully interactive. The other two
display **saved artifacts** loaded once at startup via `app/experiments.py`;
nothing is retrained or refit, and global dashboard filters do not apply.

## Athlete Clustering sources (Notebook 07)

| Artifact | Used for |
|---|---|
| `reports/athlete_cluster_metrics.json` | overview text (n=5,078, K=3, silhouette 0.335, PCA var 88.7%), silhouette-by-K chart (K-Means `scan_b` + Agglomerative `agglo_b`), cluster sizes chart |
| `reports/athlete_cluster_profiles.csv` | profile comparison chart + per-cluster profile card (cluster dropdown) |
| `reports/figures/fig_cluster_pca.png` | PCA 2D projection image (PCA = visualisation only, distances compressed) |

Cluster medalist % is shown strictly as post-hoc descriptive info — medals
were never clustering features. K=3 chosen over K=2 (silhouette 0.341) for
interpretability; stated on-screen.

## Country Medal Regression sources (Notebook 08, corrected 206-NOC universe)

| Artifact | Used for |
|---|---|
| `reports/country_regression_metrics.json` | test MAE/RMSE/R² per model (original medal scale) |
| `reports/country_regression_cv.json` | pooled out-of-fold CV R² — labelled as such; log-target model back-transformed via `expm1`, so all CV values are on the original scale |
| `reports/country_regression_predictions.csv` | actual-vs-predicted + residual charts, driven by model dropdown (42 test NOCs × 4 models) |
| `reports/country_regression_feature_importance.csv` | RF importance chart (n_events 0.26 > n_female 0.22 > n_athletes 0.19) |
| `reports/country_regression_coefficients.csv` | standardised LR coefficients table |

Population facts shown: 206 participating NOCs = 92 positive + 114 zero-medal;
Σ Total = 1,043. Limitations notice displayed (same-edition explanatory
analysis, not future-Games forecasting).

## Loading strategy & failure mode

All artifacts are read lazily once per process (`experiments._cache`). Missing
files produce an explicit "unavailable — re-run the notebook" notice instead of
crashing; chart functions fall back to `empty_notice_figure`.

---

# Task 13.9 — Inference monitoring (classification section only)

## What was added

- `app/monitoring.py` — opt-in anonymous W&B logging for classification
  predictions, plus in-memory event buffer and optional feedback.
- Classification tab UI: a monitoring status line under the Predict button,
  "Helpful"/"Not helpful" feedback buttons, and a session feedback counter.
- `_ml_predict` refactored into `_ml_predict_core` (returns HTML + result
  dict incl. `latency_ms` measured with `time.perf_counter()` around the
  pipeline `predict_proba` call — model inference only, not browser/network
  time) with a backward-compatible wrapper; clustering/regression sections
  unchanged.

## Enable / disable

Off by default. Enable per process:

```powershell
$env:WANDB_LOG_INFERENCE="true"   # also accepts 1 / yes
$env:WANDB_ENTITY="..."           # optional, defaults to logged-in entity
$env:WANDB_PROJECT="..."          # optional, default paris-2024-olympics-ml
```

Requires existing `wandb login` or `WANDB_API_KEY`. If W&B is unavailable
the status line says so and predictions still work.

## Logged fields (anonymous)

`event_id`, `seq`, `timestamp_utc`, `model` (a/b), `predicted_class`,
`probability`, `threshold`, `latency_ms`, and coarse features only:
`age_bin`, `height_bin`, `gender`, `country_code`, `discipline`, `function`.
**Never** names, athlete codes, or free text. Invalid inputs are not logged.

## Monitoring outputs (when enabled)

- Per-event metrics: `inference/probability`, `inference/predicted_medalist`,
  `inference/latency_ms`, `inference/model_{a,b}` (run `live_inference_v1`).
- Every 25 events + on exit: `inference_events` wandb.Table (session window)
  and `monitor/*` summary metrics — event totals, predicted-class counts,
  mean probability/latency, per-bin feature counts, 10-bin probability
  histogram, feedback counts.
- Feedback: 👍/👎 binds to the latest event id only; no personal data.

## Honest scope

Descriptive distribution monitoring only — counts and histograms, **not**
formal statistical drift detection. Latency includes the one-time joblib
model load on the first prediction of a process (~1.7 s for the 96 MB RF);
warm calls are single-digit ms.
