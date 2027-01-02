---
title: Paris 2024 Olympics ML Dashboard
emoji: 🏅
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: "6.34.0"
python_version: "3.12.12"
app_file: app.py
---

# Advanced ML Deployment & Rich Analytics — Paris 2024 Olympics

University mini-project: exploratory analysis and classical machine learning
on the **Paris 2024 Olympic Summer Games** dataset, delivered as an
interactive **Gradio dashboard** with **Weights & Biases** experiment tracking.

## Objectives

- Build a reproducible data pipeline from raw Kaggle CSVs to clean parquet
  tables, with documented cleaning decisions and validation reports.
- Explore the data (EDA) and engineer an athlete-level ML dataset.
- Train and honestly evaluate **classification** models for medalist status.
- Run two further classical-ML experiments: **athlete clustering** and
  **country medal-total regression**.
- Present everything in a single interactive Gradio dashboard.

## Dataset

**Paris 2024 Olympic Summer Games** dataset (Kaggle) by **piterfm**:
<https://www.kaggle.com/datasets/piterfm/paris-2024-olympic-summer-games>
— licensed **CC BY-NC-SA 4.0** (verified via Kaggle API).

Athletes, coaches, teams, events, venues, schedules, results and medals —
11,113 athlete profiles, 329 events, 2,315 athlete-level medallist records,
92 medal-winning NOCs (1,043 official medal awards).

Download the CSVs into `data/raw/` (see *Data files* below). Raw data is
**not committed** to git. Processed parquet tables in `data/processed/` are
committed as CC BY-NC-SA 4.0 derivatives — see
[`DATA_SOURCES_AND_LICENSES.md`](DATA_SOURCES_AND_LICENSES.md) for the full
attribution and licensing breakdown (Kaggle data, IOC/ODF reference
documents, OpenStreetMap/Wikidata venue coordinates).

## Project layout

```
seds-project/
├── data/
│   ├── raw/           # Original Kaggle CSVs (gitignored — re-download)
│   ├── processed/     # Cleaned parquet tables (committed; dashboard runtime data)
│   └── external/      # Hand-built reference data (NOC→continent/ISO3, venue coords)
├── src/               # Data pipeline: config, loaders, cleaning, runner
├── app/               # Gradio dashboard (data, charts, models, experiments, smoke test)
├── models/            # Trained joblib pipelines + model_metadata.json
├── notebooks/         # 8 executed notebooks (EDA → W&B → clustering → regression)
├── reports/           # All generated reports, metrics JSON, figures
├── requirements.txt
└── .gitignore
```

## Setup

Requires Python 3.11+.

```bash
python -m venv .venv
# Windows:
.venv/Scripts/python -m pip install -r requirements.txt
# macOS/Linux:
# source .venv/bin/activate && pip install -r requirements.txt
```

## Data files

The dashboard needs only `data/processed/*.parquet` and
`data/external/*` — both are committed, so a fresh clone runs immediately.

To **rebuild** the processed data from scratch you need the raw Kaggle CSVs
in `data/raw/` (athletes, coaches, teams, events, venues, schedules,
schedules_preliminary, medals, medallists, medals_total, nocs + `results/*.csv`
per sport). Then:

```bash
.venv/Scripts/python src/run_pipeline.py
```

## Running the dashboard

From the project root:

```powershell
.\.venv\Scripts\python.exe app.py
```

Opens at http://127.0.0.1:7860 (local only). Five tabs:

- **Overview & KPIs** — medal KPIs, donut, top-10 standings. Global filters
  (country/NOC, sport, medal type) are shared across the filter-aware
  dashboard views; Athlete Clustering and Country Medal Regression use
  fixed experiment populations and are not affected by these filters.
- **Global & Continental** — world choropleth, continent→country→sport
  treemap, continent medal bars (NOC→continent reference + ISO3 polygons).
- **Athlete Profiles** — case-insensitive name search over the filtered
  athlete pool, profile cards, age violin/box and gender distributions.
- **Competition Arena & Schedule** — session timeline, Gantt, venue map
  (curated coordinates for all 35 venues), schedule table.
- **Machine Learning** — three nested sections:
  - *Athlete Classification* — interactive prediction with two trained
    pipelines (RF with country feature; Logistic Regression without),
    probability vs decision threshold, global feature relevance, verified
    metrics.
  - *Athlete Clustering* — saved K-Means results (K=3 on age+height+gender,
    n=5,078), PCA projection, silhouette-by-K, cluster profiles.
  - *Country Medal Regression* — saved regression comparison over 206 NOCs
    (92 medal winners + 114 zero-medal participants), test metrics, CV,
    predictions/residuals, feature importance.

Smoke test (no server needed):

```powershell
.\.venv\Scripts\python.exe -m app.smoke_test
```

## ML experiments

| # | Notebook | Experiment | Headline result |
|---|----------|-----------|-----------------|
| 03/05 | `03_model_training`, `05_final_models` | Medalist classification | Model A (RF+country): test PR-AUC 0.746 but NOC-grouped 0.212; Model B (LogReg, no country): test PR-AUC 0.309, grouped 0.246 — honest generalization gap documented |
| 07 | `07_athlete_clustering` | K-Means/Agglomerative on age+height+gender | K=3 chosen for interpretability (silhouette ≈0.335); clusters ≈ gender/stature groups — exploratory, not official categories |
| 08 | `08_country_medal_regression` | Country medal-total regression (206 NOCs) | Dummy, Linear Regression, Random Forest and RF with log1p target: pooled out-of-fold CV R² ≈ +0.70 (best test R² 0.778, RF-log1p) vs Dummy ≈ 0 on original scale; associations, not causation |

All metrics, caveats and limitations are in `reports/` — see especially
`final_model_report.md`, `athlete_clustering_report.md`,
`country_medal_regression_report.md`, `model_explainability.md`,
`wandb_final_audit.md`. The full academic project report is published as
[PDF](reports/academic_final_report.pdf) (editable
[DOCX](reports/academic_final_report.docx), Markdown
[source](reports/academic_final_report.md)).

**Honest limitations:** models are trained and evaluated on a single Olympic
edition; probabilities are not calibrated; country-level regression explains
associations, not future medal outcomes; ~54% of athletes lack height data.

## W&B

Experiments, sweeps and model artifacts are logged to the W&B project
`paris-2024-olympics-ml` (Forge/CoreWeave instance):
<https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml>

A shareable lifecycle report — dataset versioning, experiment tracking,
the Random Forest sweep, the model registry, and inference-logging
monitoring (opt-in demo; disabled in production) — is published as a
W&B Report:
<https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml/reports/Paris-2024-Olympics-%E2%80%94-MLOps-Lifecycle-&-Monitoring--VmlldzoxODQ5NjI1Nw==>

The W&B project itself is currently private; the report link above is the
reviewer-facing entry point (share link enabled). To open the full project
without a W&B login, set the project visibility to **Public** in the
project settings on the Forge instance.

The dashboard needs **no** W&B API key — the link is informational only.
Notebook 06 documents the optional `wandb login` / `WANDB_API_KEY` flow.

## Technology stack

Python · pandas · NumPy · scikit-learn · PyArrow · Plotly · Gradio 6 ·
Jupyter (nbformat/nbconvert) · W&B · country_converter · lxml

## Deployment

**Live on Render (Free plan):**
<https://paris-2024-olympics-ml-2.onrender.com/>

- Service: `paris-2024-olympics-ml-2` (Render, Frankfurt, Free instance)
- Branch: `main` · build `pip install -r requirements.txt` · start `python app.py`
- Required env var: `MODEL_A_VARIANT=compact` (selects the memory-efficient
  100-tree Model A; without it the app falls back to the original 200-tree
  model, which exceeds the Free instance's 512 MB RAM limit)
- A Hugging Face Spaces deployment remains a possible future alternative.

## Licensing & attribution

This repository mixes original work with third-party data under different
licenses — see [`DATA_SOURCES_AND_LICENSES.md`](DATA_SOURCES_AND_LICENSES.md)
for the complete breakdown:

- **Kaggle dataset** (piterfm): **CC BY-NC-SA 4.0** — non-commercial use,
  share-alike; `data/processed/` derivatives carry the same license.
- **IOC Olympic Data Feed** reference pages: IOC copyright, ODF license —
  copies in `data/external/` carry attribution notices.
- **Venue coordinates**: © OpenStreetMap contributors (ODbL) + Wikipedia/
  Wikidata attribution — also shown inside the dashboard map tab.

## Repository notes

- `models/random_forest_known_country.joblib` is ~96 MB — GitHub's hard limit
  is 100 MB; **both `.joblib` model files are tracked via Git LFS**
  (see `.gitattributes`).
- `data/raw/` is intentionally untracked (Kaggle downloads).
- No secrets are committed; W&B auth uses environment/login flow only.
