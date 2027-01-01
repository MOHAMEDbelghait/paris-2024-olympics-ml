# Paris 2024 Olympics ML Project — Presentation Guide

Purpose: everything you need to explain and defend this project in ~8–10
minutes, plus material to answer professor questions. Every number below was
verified against the experiment reports, metrics JSON files, and
`models/model_metadata.json` — nothing is invented.

Repo: https://github.com/MOHAMEDbelghait/paris-2024-olympics-ml

---

## 1. Project introduction

### What it is
A university project in **Advanced Machine Learning Deployment & Rich
Analytics**. It takes the official Paris 2024 Olympic Summer Games dataset
(Kaggle, by *piterfm*, CC BY-NC-SA 4.0), builds a clean data pipeline, runs
three classical-ML experiments, tracks experiments with Weights & Biases, and
delivers everything as a single interactive **Gradio dashboard**.

### The problem it addresses
Olympic data is messy: 11 CSV tables, inconsistent identifiers, team events
that inflate medal counts, ~54% missing athlete heights, and no continent or
map coordinates. The project answers: *can we clean this reliably, and can
classical ML extract honest, non-trivial insight from a single Games edition?*

### Why this dataset is interesting
- Rich relational structure: athletes ↔ events ↔ medals ↔ venues ↔ schedules.
- Real-world messiness: polymorphic keys, NOC vs citizenship mismatches,
  squad-member medal ambiguity, duplicate schedule rows.
- Rich analytics potential: medals by country/continent/sport, athlete
  demographics, venue geography, scheduling.

### Main objectives (what was actually delivered)
1. Reproducible pipeline: raw CSVs → validated parquet tables.
2. EDA with documented data-quality issues (nothing silently fixed).
3. Three ML experiments: medalist **classification**, athlete **clustering**,
   country medal-total **regression**.
4. Experiment tracking + reproducible artifacts (W&B, model metadata).
5. One interactive dashboard exposing all of it.

### Why ML is useful here
- **Classification:** estimate medalist probability from pre-competition
  attributes (age, height, gender, discipline, NOC).
- **Clustering:** discover natural athlete profile groups without labels.
- **Regression:** quantify how delegation size/program breadth associate with
  national medal totals.

### What the final app lets users do
- Filter everything by country, sport, medal type.
- Explore KPIs, world choropleth, treemaps, athlete profiles, schedules.
- Interactively predict medalist probability for a hypothetical athlete.
- Browse saved clustering and regression results.

### Opening speech (~30 s)
> "Hi, I'm Mohamed. My project is an end-to-end machine-learning analytics
> pipeline for the Paris 2024 Olympics. I took a raw Kaggle dataset — over
> eleven thousand athletes, three hundred events, a million-odd medal
> records — cleaned and validated it, trained three classical ML models,
> tracked every experiment in Weights & Biases, and packaged everything into
> an interactive Gradio dashboard. The interesting part isn't just the
> models — it's how honestly we had to evaluate them, because Olympic data
> from a single edition is full of traps like country memorization and
> missing data. Let me walk you through it."

---

## 2. Architecture & technology stack

### Data flow

```mermaid
flowchart LR
    A[Kaggle CSVs<br/>data/raw - gitignored] --> B[src/ pipeline<br/>load, clean, validate]
    B --> C[data/processed/*.parquet<br/>13 clean tables - committed]
    C --> D[EDA notebook 01]
    C --> E[ML prep notebook 02<br/>ml_dataset.parquet]
    E --> F[Classification nb 03/05<br/>2 saved pipelines]
    E --> G[W&B tracking nb 06<br/>runs, sweep, artifacts]
    E --> H[Clustering nb 07<br/>K-Means K=3]
    C --> I[Regression nb 08<br/>206 NOCs]
    F --> J[models/*.joblib<br/>+ model_metadata.json]
    H --> K[reports/* cluster artifacts]
    I --> L[reports/* regression artifacts]
    C --> M[app/ Gradio dashboard<br/>data + charts + models + experiments]
    J --> M
    K --> M
    L --> M
    M --> N[Gradio UI :7860<br/>5 tabs, 3 ML sections]
```

### Folder roles

| Folder | Role |
|---|---|
| `data/` | `raw/` = original Kaggle CSVs (gitignored, re-downloadable); `processed/` = cleaned parquet the dashboard actually reads; `external/` = hand-built reference data (NOC→continent/ISO3, venue coordinates from OSM/Wikidata) |
| `src/` | Reusable pipeline code: config, loaders, cleaning rules, runner — so processing is reproducible, not notebook-only |
| `notebooks/` | 8 executed Jupyter notebooks: EDA → ML prep → training → explainability → final models → W&B → clustering → regression |
| `models/` | Two saved sklearn Pipelines (.joblib) + `model_metadata.json` (features, thresholds, metrics, limitations) |
| `app/` | Gradio app: `data.py` (loading/filters), `charts.py` (Plotly builders), `models.py` (inference), `experiments.py` (saved ML artifacts), `dashboard.py` (UI), `smoke_test.py` |
| `reports/` | Every experiment report, metrics JSON/CSV, and figure — the audit trail |

### Stack
Python · pandas · NumPy · scikit-learn · PyArrow · Plotly · Gradio 6 ·
Jupyter · W&B · country_converter · lxml · Git + Git LFS.

### How to explain it simply
> "Raw data goes through a Python pipeline into clean tables. Notebooks do
> the analysis and save results. The dashboard never retrains anything — it
> loads the saved tables, models, and reports, so it's fast and
> reproducible."

---

## 3. Dataset & data preparation

### Source
Kaggle dataset **"Paris 2024 Olympic Summer Games"** by **piterfm**
(<https://www.kaggle.com/datasets/piterfm/paris-2024-olympic-summer-games>),
license **CC BY-NC-SA 4.0** (verified via Kaggle API). 11 tables; the main
ones:

| Table | Rows | Role |
|---|---|---|
| athletes | 11,113 | one row per athlete (`code` unique), 38 cols |
| medallists | 2,315 | per-athlete medal records |
| medals | 1,044 | award-level medal records |
| medals_total | 92 | official NOC standings |
| events | 329 | 45 sport labels |
| schedules | 3,887 | competition sessions |
| venues | 35 | venue catalog (no coordinates in source) |
| nocs | 224 | NOC lookup |
| teams / coaches / results | 1,698 / 974 / 21,316 | squads, staff, per-sport results |

### Key inconsistencies found (documented, not hidden)
1. **`medals.csv` = 1,044 rows vs `medals_total` = 1,043** — one row
   (Indonesia women's singles badminton bronze) has `medal_code = NaN`.
   Traced to a single record; both numbers are real and disclosed.
2. **47 `medallists` rows have `is_medallist=False` but a medal_type** — all
   team-event squad members (relays, equestrian teams). This drives the
   label decision below.
3. `athletes.country` vs `nationality` differ in 189 rows → we always filter
   on `country_code` (the NOC), never mix them.
4. `events.event` is not unique (288/329) → key on (sport, event).
5. Schedule venue names match `venues.csv` only ~48% → explicit 40→35 alias
   table built; 0 unmatched.
6. Height valid for only 45.7%; **weight only 2.8% → dropped entirely**.
7. `results/*.csv` uses slug participant IDs, not `athletes.code` → weak
   linking only.

### Normalization decisions
- **NOC/country:** canonical 3-letter `country_code` everywhere; continent
  from the official Olympic Data Feed `NOC.htm`; ISO-3 via `country_converter`
  for the map (204/206 medal NOCs map; `AIN` and `EOR` correctly excluded —
  they're non-geographic).
- **Age:** derived as `(2024-07-26 − birth_date)/365.25`; one age-12 value
  flagged as suspect but kept.
- **Raw preserved:** `data/raw/` untouched; all cleaning is additive in
  `src/` → `data/processed/` parquet.

### Classification target — the important decision
`won_medal = 1` if the athlete appears **anywhere in `medallists.csv`**
(Option A), **including the 47 team-squad rows regardless of
`is_medallist`**.

Why: those 47 athletes were part of a medal-winning squad — in a relay or
team event they *did* win a medal even though no individual medal was
awarded to them. Excluding them (Option B, `is_medallist=True`) would
mislabel real medal winners. Implication: 2,054 positives (18.5%); the
alternative Option B yields **2,013 positives (18.1%)** — verified directly
against `medallists.parquet` (2,013 unique athletes with
`is_medallist=True`). The 47 ambiguous rows cover only **41 distinct
athletes** (some appear in multiple squad rows), which is why
2,054 − 2,013 = 41, not 47.

### Likely professor questions on data
- *"Why keep raw data unchanged?"* → reproducibility + auditability; all
  fixes are explicit pipeline steps, not silent edits.
- *"How do you handle missing height?"* → kept as NaN + `height_missing`
  flag; median imputed **inside the pipeline, fitted on train only** — no
  test leakage.
- *"Any leakage?"* → medals/medallists/results excluded from features;
  `n_events` flagged as borderline (opportunity proxy); preprocessors
  fitted on train only.
- *"Why is `country` vs `nationality` a problem?"* → NOC ≠ citizenship
  (e.g. naturalized athletes); mixing them corrupts country-level analysis.

---

## 4. The three ML experiments (the core of the defense)

### A. Athlete medalist classification

**Research question:** can we predict whether an athlete wins a medal from
pre-competition attributes?

- **Data/target:** `ml_dataset.parquet`, 11,113 athletes; `won_medal`
  binary, **18.5% positive** (2,054/9,059) → stratified 80/20 split
  (train 8,890 / test 2,223, seed 42).
- **Algorithms compared:** Logistic Regression, Decision Tree, Random
  Forest — each under feature set A (basic) and B (extended, +`n_events`).
- **Preprocessing:** sklearn `Pipeline` → `ColumnTransformer`: median
  imputation + `StandardScaler` on numerics; `OneHotEncoder
  (handle_unknown='ignore')` on categoricals (gender, country_code,
  discipline, function) + missingness flags (`height_missing`,
  `age_outlier`, `n_events_missing`).
- **Thresholds:** chosen on **train out-of-fold F1**, never on test.
- **Metrics:** accuracy, precision, recall, F1, ROC-AUC, **PR-AUC**
  (PR-AUC is the honest metric under 18.5% imbalance — accuracy is
  misleading).
- **Two validations:** random split AND **GroupKFold by `country_code`**
  (5 folds) — the grouped version simulates predicting athletes from NOCs
  never seen in training.

**Comparison results (test PR-AUC, feature set B):**

| Model | PR-AUC | F1 | Note |
|---|---|---|---|
| RandomForest | 0.746 | 0.682 | best overall |
| LogisticRegression | 0.420 | 0.477 | |
| DecisionTree | 0.420 | 0.460 | overfits less but weak |

**The two final models:**

| | Model A | Model B |
|---|---|---|
| Algorithm | RandomForest (200 trees) | LogisticRegression |
| Features | 10, **includes `country_code`** | 9, **excludes it** |
| Threshold | 0.40 | 0.50 |
| Test PR-AUC | **0.746** | 0.309 |
| Test F1 | 0.681 | 0.404 |
| NOC-grouped PR-AUC | **0.212 ± 0.027** | **0.246 ± 0.032** |

**Why Model A collapses on unseen countries (the key insight):**
`country_code` is the single most important feature (RF importance 0.39,
permutation drop 0.51). On a random split, athletes from the same NOC
appear in both train and test — the model *memorizes* "USA athletes win"
rather than learning transferable patterns. GroupKFold removes each NOC
entirely from training, and PR-AUC drops from 0.746 → 0.212. Model B
sacrifices country information, gets a lower random-test score (0.309),
but degrades gracefully on unseen NOCs (0.246) — a much smaller gap.

**Calibration caveat:** predicted probabilities are **ranking scores, not
calibrated confidences** — a 0.7 doesn't mean "70% chance"; it means
"higher than 0.4". We never claim calibration.

**Limitations:** single edition; `n_events` is an opportunity proxy;
accuracy is meaningless at 18.5% positives; 9 disciplines have <10
positives.

### B. Athlete clustering

**Research question:** can athletes be grouped into meaningful profiles
from physical/demographic attributes alone — *without* using medals?

- **Unsupervised** → no target, no train/test. Features: `age`,
  `height`, `gender` only. Medal data used **only after** clustering, as
  descriptive stats.
- **Why scaling matters:** Euclidean distance is dominated by the
  larger-scale feature; `StandardScaler` puts age and height on comparable
  scales before K-Means.
- **Coverage caveat:** only **5,078 athletes (45.7%)** have both age and
  height → complete-case analysis; the subset has a lower medal rate
  (17.1% vs 18.5%) — selection bias disclosed.
- **Algorithms:** K-Means (K=2–6) + Agglomerative (Ward) comparison;
  silhouette score + elbow for K selection; PCA for 2D visualisation.

**K selection:** silhouette on approach B — K=2: **0.341**, K=3: **0.335**,
K=4: 0.322. K=2 scored highest but was **degenerate**: it split almost
purely on gender (89.7% female/170 cm vs 8.2% female/188 cm) — not an
informative "profile". **K=3 chosen** for interpretability: silhouette
within 0.006 of max, non-degenerate sizes, richer profiles.

**The 3 clusters (verified from `athlete_cluster_profiles.csv`):**

| Cluster | n | % | Age | Height | %F | Medalist % | Character |
|---|---|---|---|---|---|---|---|
| 0 | 2,097 | 41.3% | 27.0 | 169 cm | 95.9% | 15.8% | younger, smaller-stature, female-dominated |
| 1 | 1,786 | 35.2% | 24.0 | 184 cm | 10.6% | 16.0% | younger, taller, male-dominated |
| 2 | 1,195 | 23.5% | 32.4 | 188 cm | 22.7% | 21.0% | older, tallest, mixed, highest medal share |

PCA 2D explains **88.7%** of variance (visualisation only — distances
compressed).

**Honest interpretation:** the clusters largely **re-discover sex
differences in stature** — scientifically unsurprising, limited novel
insight. They're statistical groupings, NOT official categories, and say
nothing causal about performance. Discipline was deliberately not a
feature (45-level one-hot too sparse).

### C. Country medal-total regression

**Research question:** how well do delegation characteristics explain a
country's official medal total?

- **Regression, not classification:** target `medals_total.Total` is a
  count (0–126), so we predict a number.
- **Corrected universe (Task 12.2.1):** all **206 participating NOCs** —
  92 medal winners + **114 zero-medal participants** (the earlier version
  only had the 92 winners, which biased the task). Σ Total = 1,043
  preserved exactly.
- **Features:** delegation-level only — `n_athletes`, `n_female`, `n_male`,
  `pct_female`, `mean_age`, `n_disciplines`, `n_events`. No medal-derived
  inputs, no country identity.
- **Models:** DummyRegressor baseline → Linear Regression → Random Forest
  → RF with `log1p` target transform. 80/20 split (164 train / 42 test) +
  5-fold CV on train via out-of-fold predictions.

**Test metrics (n=42, verified):**

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| Dummy (mean) | 8.49 | 16.68 | −0.06 |
| Linear Regression | 4.72 | 8.95 | 0.696 |
| Random Forest | 3.84 | 9.00 | 0.692 |
| RF (log1p target) | **3.22** | **7.65** | **0.778** |

**CV results — pooled out-of-fold, original medal scale (verified):**

| Model | CV R² | CV MAE | CV RMSE |
|---|---:|---:|---:|
| Dummy | −0.03 | 5.92 | 13.70 |
| Linear Regression | **+0.70** | 3.39 | 7.36 |
| Random Forest | **+0.71** | 2.36 | 7.29 |
| RF (log1p) | +0.54 | 2.35 | 9.14 |

**How to explain the numbers honestly:**
- Real models clearly beat Dummy (CV R² ≈ +0.70 vs −0.03) — unlike an
  earlier medal-winners-only version where CV was ≈ 0.
- **But** the task got easier: with 114 zero-medal NOCs, predicting ~0 for
  small delegations captures most signal → high R² partly reflects
  **zero-inflation**, not fine-grained count prediction (RF test MAE ≈ 3.8
  medals on counts up to 126).
- Per-fold R² is **unstable** (e.g. Linear folds range −2.77 to +0.78) — one
  unusual NOC can destroy a fold. The pooled OOF figure is more stable than
  any single fold, which is why CV looks stronger than individual folds.
- **Top associations:** `n_events` 0.26 > `n_female` 0.22 > `n_athletes`
  0.19 — delegation **size and program breadth** dominate. These proxy
  national resources/qualification systems/host effects — **associations,
  not causation**.
- **Not a forecasting system** — features and medal totals are from the
  same edition; it explains Paris 2024, it doesn't predict LA 2028.

---

## 5. Dashboard walkthrough (5 tabs)

Launch: `.\.venv\Scripts\python.exe app.py` → http://127.0.0.1:7860

**Global filters** (top of every tab): Country/NOC, Sport, Medal type
multi-selects + Clear button. Empty = all.

| Tab | Shows | Data | Filters | Example question it answers |
|---|---|---|---|---|
| **1. Overview & KPIs** | 5 KPI cards (athletes, NOCs, sports, medal records, events), medal donut, top-10 standings | athletes/medallists/medals/medals_total | all 3 (with documented exceptions: Events ignores country/medal; standings ignore sport) | "How many athletes did France send, and how many medals?" |
| **2. Global & Continental** | world choropleth, continent→country→sport treemap, continent×medal bars | medals ⨝ geo reference | all 3 | "Which continents dominate gold medals?" |
| **3. Athlete Profiles** | name search → profile card (discipline, height, age, coach text, medalist status), age violin/box, gender chart | athletes + medallists | all 3 | "Show me Simonne Biles' profile and the age distribution of medalists." |
| **4. Competition Arena** | sessions-per-day timeline, Gantt by venue, venue map, schedule table | schedules + venues + coordinates | sport + local date/status/venue (country/medal N/A — sessions have no nation) | "What happened at the Olympics on August 5th, and where?" |
| **5. Machine Learning** | 3 nested sections | models + saved artifacts | none on saved sections (stated on-screen) | see below |

**ML tab — three nested sections:**
1. **Athlete Classification** — pick Model A or B, fill the athlete form →
   medalist probability vs threshold, predicted class, global feature
   relevance, verified metrics incl. the random-vs-grouped gap.
2. **Athlete Clustering** — saved K-Means results: PCA scatter, silhouette
   by K, cluster size/profile charts, per-cluster card.
3. **Country Medal Regression** — saved results: metrics table (test + CV),
   model dropdown → actual-vs-predicted + residuals, RF feature importance,
   LR coefficients.

**Suggested live demo sequence** (~90 s, minimal clicks):
1. Overview: show KPIs, then filter Country=France → donut/standings update.
2. Global tab: choropleth + treemap (no clicks needed).
3. Athlete Profiles: search one famous athlete → profile card.
4. ML tab → Classification: pick Model A, fill form quickly, show
   probability + threshold; toggle Model B to show country field disappear.
5. ML tab → Clustering: show PCA + silhouette chart, click cluster dropdown.
6. ML tab → Regression: show metrics table, switch model dropdown once.

---

## 6. W&B explanation

- **Why W&B:** the course requires experiment tracking; it gives a durable,
  shareable record of every run, sweep, and artifact — better than local
  notebooks alone.
- **What was tracked:** 6 baseline runs (3 algorithms × 2 feature sets) with
  hyperparameters, metrics, ROC/PR curves, confusion matrices; a 10-trial
  random hyperparameter sweep (best val PR-AUC 0.677); dataset artifact
  `olympics_ml_dataset:v0`; two model artifacts with lineage metadata;
  evaluation figures; a 5-record inference-logging demo.
- **Honest status:** artifacts are uploaded and browsable, but **Model
  Registry membership is unverified** — a manual "Add to Registry" click may
  still be needed. The `sweep_trials` table failed to upload (data lives in
  individual runs instead). **No production monitoring is claimed** — the
  inference log is a demo.
- Dashboard link: https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml

---

## 7. Honest weaknesses & future improvements

| Weakness | Why it matters | Realistic improvement |
|---|---|---|
| Single Olympic edition | no temporal validation; can't claim future prediction | add Paris 2020/2016 data if available, or hold out by event |
| 54% missing height | clustering on 45.7% subset = selection bias | source height from other datasets or report bounds |
| Country memorization | Model A's 0.746 is partly NOC lookup | already mitigated by Model B + GroupKFold; could add country-level aggregates instead of raw NOC |
| Clusters ≈ gender/stature | limited novel insight | add discipline one-hot, physique ratios, or sport-specific clustering |
| n=206 regression, zero-inflated | unstable folds, R² inflated by zeros | more editions, hurdle/two-part models, quantile regression |
| No future-Olympics validation | can't forecast | explicitly out of scope — document as explanatory only |
| Approximate venue centroids | 10 venues flagged approximate | survey-grade coordinates or OpenStreetMap way geometry |
| Static ML dashboard sections | clustering/regression don't respond to filters | acceptable — they're saved-experiment viewers; could add filter-aware aggregation later |
| W&B registry unverified | artifact governance incomplete | one manual UI step |

---

## 8. Suggested 8–10 minute structure

| Time | Section | Content |
|---|---|---|
| 0:00–1:00 | Intro | opening speech + project goal |
| 1:00–2:30 | Dataset & architecture | tables, messiness, pipeline diagram, folder roles |
| 2:30–4:00 | Data prep | key inconsistencies, medal-label decision, leakage controls |
| 4:00–6:30 | Three ML experiments | classification (emphasize grouped-CV gap), clustering (K=3 rationale), regression (zero-inflation honesty) |
| 6:30–8:00 | Dashboard demo | live walkthrough sequence above |
| 8:00–9:00 | Results, W&B, limitations | metrics recap + honest weaknesses |
| 9:00–10:00 | Q&A buffer / conclusion | |

**Closing line:**
> "The models aren't magic — the real result is that we can tell you
> exactly where they work, where they memorize, and where the data itself
> runs out. That's what honest ML deployment looks like."

---

## 9. One-page cheat sheet (memorize these numbers)

- 11,113 athletes · 329 events · 1,043 official medals · 206 NOCs · 18.5% medalist rate
- Model A: RF+country, thr 0.40 — test PR-AUC **0.746**, grouped **0.212**
- Model B: LogReg no-country, thr 0.50 — test PR-AUC **0.309**, grouped **0.246**
- Clustering: n=5,078 (45.7%), K=3, silhouette 0.335 (K2=0.341 degenerate), PCA 88.7%
- Regression: 206 NOCs (92+114 zeros), RF-log1p test R² **0.778**, CV R² ≈ +0.70
- GitHub: github.com/MOHAMEDbelghait/paris-2024-olympics-ml · W&B project linked in README
