# Paris 2024 Olympics: Machine Learning, Rich Analytics, and MLOps Dashboard

**BELGHAIT MOHAMED — G02**

**DAHDOH RAFIK ISLAM — G04**

École Supérieure en Informatique de Sidi Bel Abbès (ESI-SBA)

**Course:** Software engineering for data science

**Instructor:** Belkacem KHALDI

**Academic year:** 2026/2027

\newpage

## Abstract

This report presents an end-to-end machine learning and analytics project built on the Paris 2024 Olympic Summer Games dataset compiled and published on Kaggle. Starting from this multi-table dataset, we constructed a reproducible data pipeline, performed exploratory analysis under explicitly documented data-quality constraints, and trained three complementary classical machine-learning models: athlete medal classification (Random Forest and Logistic Regression under two feature regimes), athlete clustering (K-Means on standardized anthropometric and demographic features), and country-level medal-total regression (Random Forest with plain and log-transformed targets). Principal experiments were tracked with Weights & Biases (W&B) on a Forge instance, and the resulting model artifacts were versioned and registered in a W&B Model Registry; the complete system was delivered as an interactive Gradio dashboard deployed on Render's free tier. We report results honestly: random-split classification scores are strong for the country-aware model but collapse under country-grouped validation, revealing substantial country memorization; clustering largely rediscovers gender and stature differences within a height-complete subset; and the regression models are explanatory analyses of a single Games edition rather than forecasts. The report documents methodology, results, evaluation weaknesses, deployment engineering (including a 512 MB memory constraint addressed by a compact model variant), and directions for future work.

**Keywords:** Olympic analytics, medal prediction, Random Forest, Logistic Regression, K-Means clustering, regression, MLOps, W&B, Gradio, Render.

## Table of Contents

## 1. Introduction

The Olympic Games are among the largest recurring international sporting events, producing rich, structured, publicly available data on athletes, delegations, events, venues, and results. The Paris 2024 edition provides a particularly attractive case study: it is recent, well documented, and distributed as a multi-table dataset covering every participating National Olympic Committee (NOC). At the same time, Olympic data is notoriously messy — polymorphic identifiers, team events that complicate medal attribution, heavy missingness in anthropometric fields, and ambiguous definitions of what it means for an athlete to "win a medal."

This project addresses that messiness directly. Rather than a single model, we built a complete analytical pipeline that (i) cleans and validates the raw data, (ii) derives an honest medal label, (iii) trains and evaluates three classical machine-learning tasks, (iv) tracks the principal experiments and versions every model artifact with an MLOps platform, and (v) exposes all results through a single interactive web dashboard deployed in production.

The three machine-learning problems are:

1. **Athlete medal classification** — estimate whether an athlete wins at least one medal, under two feature regimes: one that includes country identity (Model A) and one that deliberately excludes it (Model B).
2. **Athlete clustering** — discover structure in the athlete population using only unsupervised methods.
3. **Country medal regression** — predict a NOC's total Paris 2024 medal count from delegation-level features.

A central constraint shaped every decision: **the project analyzes exactly one Olympic edition (Paris 2024)**. All models are therefore explanatory or diagnostic tools for that edition — none of them forecasts future Games, and we state this limitation explicitly wherever it matters.

The contributions of this work are: a validated relational data pipeline; an explicit, documented treatment of the medal-label ambiguity; an honest evaluation methodology that separates random-split and country-grouped validation; an implemented MLOps workflow covering experiment tracking, model artifact publication and versioning, and W&B Model Registry management; and a deployed, publicly accessible analytics dashboard.

## 2. Dataset and Data Understanding

### 2.1 Source and license

All raw data comes from the Kaggle dataset *Paris 2024 Olympic Summer Games* by piterfm [1], distributed under the **CC BY-NC-SA 4.0** license (non-commercial use, share-alike, attribution required). The dataset is distributed as an archive containing the original ZIP plus **13 top-level CSV tables** — athletes, coaches, events, medallists, medals, official medal standings, NOCs, schedules (preliminary and final), teams, technical officials, torch route, and venues — and a `results/` subdirectory with **45 per-sport result CSV files** (one per discipline): **58 CSV files in total** (59 files including the archive). All raw files are preserved untouched in `data/raw/`. External reference data is used only for enrichment and carries its own attribution: NOC/country/continent codes come from the IOC Olympic Data Feed reference pages [2], venue coordinates come from OpenStreetMap via Nominatim for 32 venues [3] and from Wikipedia/Wikidata lookups for 3 venues [8].

### 2.2 Structure and scale

The core entity is the athlete: **11,113 athlete rows** (36 columns in the raw CSV; 38 after derivation adds `birth_date_dt` and `age_years`), spanning **206 NOCs** with a near-balanced gender split (5,658 male, 5,455 female athletes). Related tables connect athletes to teams, events, results, and medals through foreign keys. The largest discipline by participation is Athletics (2,018 athletes), followed by Football and Swimming.

### 2.3 Medal data: two sources that must not be conflated

Two medal-related tables exist and answer different questions:

- `medals.csv` contains **1,044 event-level award records**, including one row per team-event squad member.
- `medals_total.csv` contains the **official medal standings**, whose `Total` column sums to **1,043**.

The single-row discrepancy is fully explained: the Indonesia women's singles badminton bronze (Gregoria Tunjung, 4 August 2024) appears in `medals_total` but its event-level row in `medals.csv` has a missing `medal_code`, so joins keyed on `medal_code` silently drop it. We therefore use `medals.csv`/`medallists.csv` for athlete-level labels and `medals_total.csv` for country-level totals, and we never treat 1,044 and 1,043 as interchangeable.

### 2.4 Exploratory findings and data-quality issues

Exploratory analysis (notebook 01; `reports/eda_summary.md`) documented:

- **Anthropometrics:** height is present for only **45.7%** of athletes (mean ≈ 179 cm); weight is present for only **2.8%** and is effectively unusable, so it is excluded from all modeling.
- **Age** is derived from birth date into `age_years`.
- **Coverage is sport-dependent:** team sports report almost no height data while racket/target sports report nearly complete coverage — a structural, not random, missingness pattern.
- Identifier polymorphism (NOC codes vs citizenship), duplicate schedule rows, and squad-member medal ambiguity required explicit cleaning rules; every fix is documented rather than silently applied.

## 3. Data Preprocessing and Feature Engineering

### 3.1 Preprocessing per task

Raw CSVs are preserved untouched in `data/raw/`; validated, analysis-ready tables are written as Parquet files under `data/processed/`. Preprocessing differs by task and is described honestly per workflow:

- **Athlete classification (notebooks 05, 10):** implemented as scikit-learn `Pipeline` objects combining median imputation, one-hot encoding of categoricals, and the classifier. The pipeline is fitted **inside each cross-validation fold and on the training split only**, so no preprocessing statistics leak from test rows. Missingness indicators (`height_missing`, `age_outlier`, `n_events_missing`) are added as explicit features because missingness itself is informative.
- **Country medal regression (notebooks 08, 11):** the seven delegation-level features are complete numeric aggregates, so no imputation pipeline is required; the Random Forest is fitted directly after the NOC-level split, with cross-validation performed on the training partition.
- **Athlete clustering (notebook 07):** `StandardScaler` is fitted on the full eligible population of 5,078 complete cases. This is correct for unsupervised clustering — there are no labels and no held-out supervised split — but it means clustering statistics are population-level, not train-only.

### 3.2 The medal label decision

Defining "won a medal" is genuinely ambiguous for team events. Two candidate labels were evaluated:

- **Option A (primary target):** an athlete is positive if they appear *anywhere* in `medallists.csv` — including as a squad member of a medal-winning team. This yields **2,054 positives (18.5%)**.
- **Option B (strict sensitivity check):** `is_medallist=True` only — **2,013 positives (18.1%)**.

The difference is 47 ambiguous squad rows covering 41 distinct athletes who appear in medal-winning team records while the strict flag is false. Option A was selected as the primary target because squad members of a medal-winning team did contribute to an Olympic medal; Option B is retained as a sensitivity analysis.

### 3.3 Feature sets

Two feature regimes were defined for classification:

- **Set A (known-country):** age, height, gender, `country_code`, primary discipline, function, engineered indicators, and event count.
- **Set B (country-independent):** the same features **without** `country_code`, used to test whether medal prediction is possible without national identity.

For regression, seven delegation-level features are aggregated per NOC: `n_athletes`, `n_female`, `n_male`, `pct_female`, `mean_age`, `n_disciplines`, `n_events`.

## 4. Machine Learning Methodology

All models are classical scikit-learn estimators [4] chosen for suitability to structured tabular data, reproducibility, manageable complexity, and practical explainability — not for uniform interpretability: Logistic Regression is directly interpretable through its coefficients, whereas Random Forest requires post-hoc impurity-based feature-importance analysis and is less directly interpretable. The experimental design follows consistent principles:

- **Reproducibility:** fixed random seeds (`random_state=42`) throughout.
- **Evaluation honesty — two distinct protocols.** *Athlete classification* reports both a random train/test split **and** a GroupKFold by `country_code`: athletes from the same NOC share latent sporting strength, so a random split leaks country identity and the grouped protocol estimates generalization to unseen delegations. *Country medal regression* instead uses a single NOC-level 80/20 train/test split plus 5-fold cross-validation on the training partition — grouped-by-country folds are meaningless there because each row already *is* a country.
- **Imbalanced targets:** medal classification is ~18.5% positive, so we report **PR-AUC** (area under the precision–recall curve) as the primary metric alongside F1, ROC-AUC, precision, and recall — accuracy is misleading on this imbalance.
- **Threshold selection:** classification thresholds (0.40 for Model A variants, 0.50 for Model B) were re-derived on validation data rather than assumed at 0.5.
- **Clustering:** unsupervised K-Means on standardized features, evaluated by silhouette score and PCA visualization; medal outcomes are used only for post-hoc description, never as clustering input.
- **Regression:** Random Forest regressors evaluated by R², MAE, and RMSE on an 80/20 NOC-level split plus 5-fold cross-validation; a log1p target transform is compared against the plain target with `expm1` back-transformation so all reported numbers remain on the original medal scale.

## 5. Athlete Medal Classification

### 5.1 Model A — Random Forest with country information

Model A is a scikit-learn `Pipeline` combining preprocessing (median imputation, one-hot encoding of categoricals including `country_code`) with a Random Forest classifier using `class_weight="balanced_subsample"`. Two artifact variants exist:

**Table 1 — Model A classification variants**

| Model variant | Trees | Test PR-AUC | Test F1 | Country-grouped CV PR-AUC | Threshold |
|---|---:|---:|---:|---:|---:|
| Original RF200 (historical baseline) | 200 | 0.7464 | 0.6807 | 0.2121 | 0.40 |
| Compact RF100 (production) | 100 | 0.7421 | 0.6762 | 0.2126 | 0.40 |

The compact RF100 loses only ≈0.004 PR-AUC while halving artifact size (48.2 MB vs 96.2 MB) — a deliberate trade-off made to fit a 512 MB hosting constraint (§8.3). RF100 is the variant deployed in production; RF200 is preserved as the historical baseline.

![](figures/fig_roc_pr.png)

*Figure 1 — ROC and precision–recall curves for the classification experiments (notebook 05 outputs). PR curves are the primary view given the ~18.5% positive rate.*

### 5.2 Model B — country-independent Logistic Regression

Model B uses the identical pipeline structure but excludes `country_code` and uses Logistic Regression with class balancing. It answers a different question: *can we predict medal success without knowing the athlete's country?* Its random test PR-AUC is ≈0.3085 and grouped-by-NOC CV PR-AUC ≈0.246 at threshold 0.50 — far below Model A's random-split numbers, which is precisely the point of the comparison.

### 5.3 Critical evaluation discussion

The most important result of this project is not a leaderboard — it is an evaluation lesson:

- Model A's random test PR-AUC of ~0.75 looks strong, but under **country-grouped cross-validation it collapses to ~0.21**. The model has largely learned *which countries are strong in which sports*, not transferable athlete-level signal.
- Model B removes that shortcut and lands near the grouped-CV range honestly, at the cost of much lower random-split scores.
- Therefore random-split results alone must not be used to claim generalization; the grouped-CV gap is the honest estimate of performance on unseen delegations.
- The scores shown in the dashboard are **ranking scores, not calibrated probabilities** — a displayed 80% does not mean an 80% real-world medal chance.

![](figures/fig_groupkfold.png)

*Figure 2 — GroupKFold-by-NOC PR-AUC distributions across folds for the country-independent feature set (Set B), comparing Logistic Regression, Decision Tree, and Random Forest.*

We do not claim Model A is "better" than Model B; they answer different questions, and the grouped evaluation shows Model A's apparent advantage is mostly country memorization.

## 6. Athlete Clustering

### 6.1 Design

Clustering is unsupervised: we ask whether the athlete population contains natural structure without using medal labels. Only athletes with **both age and height** are eligible — **5,078 athletes (45.7% coverage)**. Features are age, height, and gender (categorical), standardized with `StandardScaler`, clustered with K-Means.

### 6.2 Choosing K

Silhouette scores were nearly flat: **K=2 → 0.341, K=3 → 0.335, K=4 → 0.322**. K=2 scored highest but produced a near-degenerate split that is essentially the gender dichotomy: within each of the two K=2 clusters, ~89.7% vs ~8.2% of members are female (mean heights ~170 cm vs ~188 cm) — mathematically clean but offering little analytical value as "profiles." **K=3 was selected** as the best interpretability–quality trade-off: silhouette within 0.006 of the maximum, non-degenerate cluster sizes, and profiles separating on age, stature, and gender composition. The first two PCA components explain **88.7%** of variance for visualization.

### 6.3 Honest interpretation

The three clusters largely **rediscover differences in gender and stature** rather than revealing novel natural athlete categories — an expected outcome when clustering on age/height/gender. **Table 2 — K=3 cluster profiles (post-hoc description)** summarizes the selected solution; medal rate is descriptive only and played no role in cluster formation.

**Table 2 — K=3 cluster profiles**

| Cluster | n | % female | Mean height | Medal rate (post-hoc) | Descriptive profile |
|---|---:|---:|---:|---:|---|
| 0 | 2,097 | 95.9% | 169 cm | 15.8% | Younger, smaller-stature, female-dominated |
| 1 | 1,786 | 10.6% | 184 cm | 16.0% | Younger male athletes |
| 2 | 1,195 | 22.7% | 188 cm | 21.0% | Older, tallest, more balanced gender |

Two further caveats apply: (i) the 45.7% coverage induces selection bias (the height-complete subset has a 17.1% medal rate vs 18.5% overall); (ii) medal outcomes were used only for post-hoc description of clusters, never as clustering inputs. We report cluster profiles as descriptive structure, not as discovered talent typologies.

![](figures/fig_cluster_pca.png)

*Figure 3 — First two principal components (88.7% of variance) of the standardized clustering features, colored by K=3 assignment.*

## 7. Country Medal Regression

### 7.1 Population and features

The regression population is all **206 participating NOCs**, including the **114 zero-medal NOCs** — excluding them would bias the model toward medal winners. The target is the official `medals_total.Total` (Σ = 1,043). An 80/20 split (`random_state=42`) gives **164 training / 42 held-out NOCs**; cross-validation uses 5-fold out-of-fold prediction on the training partition only. Features are the seven delegation aggregates listed in §3.3; the dominant importances are `n_events` (0.258), `n_female` (0.220), `n_athletes` (0.188), `n_male` (0.163), and `n_disciplines` (0.144).

### 7.2 Results

**Table 3 — Country medal regression results**

| Model | Test R² | CV R² | Target transformation |
|---|---:|---:|---|
| Plain Random Forest | 0.692 | 0.709 | none (raw medal count) |
| Log1p Random Forest | 0.778 | 0.543 | `log1p` target, `expm1` back-transform |

![](figures/fig_country_pred_resid.png)

*Figure 4 — Held-out NOC predictions versus official medal totals for both regression variants, with residual diagnostics.*

### 7.3 Interpretation and caveats

The log1p variant handles the extreme right skew of medal totals (USA 126 vs many zeros) and posts the better **test** R², but its **CV** R² is substantially weaker — evidence that its test advantage is partly driven by a few high-leverage large delegations rather than stable generalization. This test/CV divergence is exactly why we report both. Feature importances are **associations, not causal effects**: delegation size, event breadth (`n_events`), and gender composition correlate with medal totals, but the model does not establish that sending more athletes *causes* more medals.

**Critical qualification:** these models relate *same-edition* delegation features to Paris 2024 outcomes. They are explanatory analyses of one Games — **not forecasts of future Olympic medal tables** — and the interactive dashboard labels held-out NOCs accordingly.

## 8. MLOps, Dashboard and Deployment

### 8.1 Experiment tracking and model registry (W&B / Forge)

The principal classification experiments were tracked in the W&B project [5] `belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml` on the Forge/CoreWeave instance — **six baseline runs**, followed by a 10-trial Random Forest hyperparameter sweep (`8mi9nb7r`, best trial `copper-sweep-8`, validation PR-AUC ≈0.677). Later analysis and production-engineering notebooks (render-memory measurement, compact-model training evaluation, and regression inference checks) were executed locally and did not each emit W&B runs; the compact Model A and the two regression models were subsequently **published** to W&B in dedicated artifact-publication runs — publication uploaded the already-trained `.joblib` artifacts and did not retrain them. The project now totals **40 runs**. The prepared dataset is versioned as `olympics_ml_dataset:v0`, and five model versions across four collections are registered in the `model-registry`:

**Table 4 — W&B Model Registry inventory**

| Collection | Version | Aliases | Model / role |
|---|---|---|---|
| `athlete-medal-rf-known-country` | v1 | `latest`, `production` | Compact RF100 — deployed Model A |
| `athlete-medal-rf-known-country` | v0 | `baseline-200-tree` | Original RF200 — historical baseline |
| `athlete-medal-logreg-unseen-country` | v0 | `latest`, `production` | Model B — country-independent LogReg |
| `country-medal-regressor-plain` | v0 | `latest`, `bundled-in-render-app` | Plain medal-count regressor |
| `country-medal-regressor-log1p` | v0 | `latest`, `bundled-in-render-app` | Log1p medal-count regressor |

The three newest artifacts were published in dedicated artifact-publication runs (no retraining) and each `.joblib` was downloaded back and verified **byte-identical (SHA-256)** to the deployed file, with metadata JSON included. A lifecycle report is published in W&B and mirrored in the repository.

### 8.2 Dashboard

The analytics layer is a single Gradio [6] application (`app/`) with five main tabs:

1. **Overview & KPIs** — headline dataset and medal statistics with global filters.
2. **Global & Continental** — medal distributions by country, continent, sport, and gender.
3. **Athlete Profiles** — searchable athlete cards (demographics, disciplines, coach, medal status, initials avatar — the dataset contains no official photos).
4. **Competition Arena & Schedule** — venues (with coordinates), events, and schedule views.
5. **Machine Learning** — three sub-sections: *Athlete Classification* (interactive Model A/B inference on user-entered athlete features), *Athlete Clustering* (precomputed K=3 profiles, PCA view, per-cluster athlete lists), and *Country Medal Regression* (precomputed analysis plots **plus** an interactive "try-it" panel that predicts any of the 206 NOCs' medal total and labels whether the NOC was in the training or held-out partition).

Interactive inference (classification, regression try-it) is computed live; clustering and the regression plots are precomputed experiment artifacts served read-only. The regression and clustering sections intentionally ignore global dashboard filters — they describe fixed experiment populations.

### 8.3 Production deployment

The application is deployed on **Render Free** [7] (512 MB RAM, Frankfurt region per `render.yaml`) at `https://paris-2024-olympics-ml-2.onrender.com/` from branch `main` (commit `19e13ed`). Models are **not** fetched from W&B at runtime: all five `.joblib` artifacts (≈148 MB total: 96.2 MB RF200, 48.2 MB compact RF100, ~1.9 MB each regression model, ~6 KB Model B) ship inside the repository via **Git LFS**. `MODEL_A_VARIANT=compact` selects the 100-tree Model A. The original 200-tree artifact remains in the repository as the **historical baseline and comparison reference** — it is *not* a safe Render Free rollback, since reverting to it restores the memory-heavy configuration associated with the earlier out-of-memory failure (§8.3). Model loading is lazy and cache-keyed by resolved artifact filename, so the two Model A variants coexist without reload conflicts; note that the dashboard's initial feature-importance panel loads one model at page open rather than waiting for a user click.

This architecture was driven by a real constraint: the original 200-tree model exceeded the free instance's memory during inference. Local measurement showed peak working-set dropping from ≈513 MB to ≈416 MB with the compact variant, and production verification confirmed the compact variant is live: a single fixed probe input (age 19, height 168 cm, female, USA, Swimming, 2 events) returns a **predicted score of 84.0%** under `MODEL_A_VARIANT=compact`, exactly matching local compact output (the original 200-tree model scores 82.5% on the same input). These are uncalibrated model scores from one probe — a fingerprint to confirm which artifact is deployed, not a probability estimate or performance benchmark. Working Model B, both regression variants, clustering, and all tabs were also verified — with no out-of-memory event during sequential verification. Honest residual risks: concurrent-request memory is untested, actual Render memory metrics were unavailable, and W&B inference logging is disabled in production (`WANDB_LOG_INFERENCE=0`), so there is no live telemetry or automated drift detection. Registry aliases are lifecycle metadata only — there is no Registry-to-Render deployment integration.

## 9. Limitations, Conclusion and Future Work

### 9.1 Limitations

1. **Single edition:** all analysis covers Paris 2024 only; no temporal validation is possible.
2. **Country memorization:** Model A's grouped-CV collapse shows it learns national strength more than transferable athlete signal.
3. **Selection bias:** clustering uses only the 45.7% of athletes with complete age+height.
4. **Cluster interpretation:** clusters largely reflect gender/stature, not novel categories.
5. **Explanatory regression:** medal regression describes one edition; it does not forecast future Games.
6. **Small regression population:** n=206 NOCs with extreme zero-inflation.
7. **Feature gaps:** height/weight coverage is limited and sport-dependent; `n_events` is an opportunity proxy, not a pure athlete trait.
8. **Deployment constraints:** 512 MB free-tier RAM required a compact model variant; concurrent load is untested; no Render memory telemetry; production inference logging is off; no automated Registry-to-Render path exists.

### 9.2 Conclusion

The project demonstrates a complete, honest machine-learning lifecycle on real, messy Olympic data: validated data engineering, three complementary models with evaluation methodology designed to expose rather than hide weaknesses, experiment tracking and registry management for the principal models, and a working public deployment under a strict memory budget. Its most valuable result is methodological — showing *why* random-split metrics alone are insufficient for country-structured data.

### 9.3 Future work

Multi-edition data for temporal validation; probability calibration; country-generalization strategies (e.g., hierarchical or sport-conditioned models); sport-specific clustering; zero-inflated or count regression for medals; larger deployment headroom; and labeled-outcome monitoring with controlled retraining workflows. None of these are implemented — they are directions, not claims.

## References

[1] piterfm, "Paris 2024 Olympic Summer Games," Kaggle dataset, 2024. [Online]. Available: https://www.kaggle.com/datasets/piterfm/paris-2024-olympic-summer-games — CC BY-NC-SA 4.0.

[2] International Olympic Committee, "Olympic Data Feed — Common Codes reference pages (NOC, Country, Continent)," ODF, 2024. [Online]. Available: https://odf.olympictech.org/ — IOC copyright, ODF License Agreement.

[3] OpenStreetMap contributors, "Nominatim geocoding results for Paris 2024 venue coordinates (32 of 35 venues)," OpenStreetMap data, ODbL 1.0. [Online]. Available: https://www.openstreetmap.org/ © OpenStreetMap contributors.

[4] F. Pedregosa et al., "Scikit-learn: Machine Learning in Python," *Journal of Machine Learning Research*, vol. 12, pp. 2825–2830, 2011.

[5] L. Biewald, "Experiment Tracking with Weights and Biases," 2020. [Online]. Available: https://wandb.ai/ (Forge/CoreWeave instance used in this project).

[6] Abubakar Abid et al., "Gradio: Hassle-Free Sharing and Testing of ML Models in the Wild," 2019. [Online]. Available: https://www.gradio.app/

[7] Render Services, Inc., "Render platform documentation," 2024. [Online]. Available: https://render.com/docs

[8] Wikimedia Foundation, "Wikipedia/Wikidata lookups for 3 venue coordinates," 2024. [Online]. Available: https://www.wikidata.org/ — Wikidata CC0; Wikipedia text CC BY-SA.

## Appendix A — Reproducibility

All analysis code is executed in Jupyter notebooks under `notebooks/`:

- `01_data_exploration.ipynb` — dataset profiling and EDA.
- `02_ml_data_preparation.ipynb` — cleaning, label construction (Option A/B), feature engineering.
- `05_final_models.ipynb` — Model A (RF200) and Model B training and evaluation.
- `07_athlete_clustering.ipynb` — K selection, K-Means, PCA visualization.
- `08_country_medal_regression.ipynb` — delegation regression, plain vs log1p.
- `09_render_memory_optimization.ipynb` — memory profiling that motivated the compact variant.
- `10_compact_model_a_finalization.ipynb` — compact RF100 artifact.
- `11_country_regression_inference.ipynb` — regression inference verification.

Processed data lives in `data/processed/` (Parquet); raw data is preserved in
`data/raw/` (git-ignored per license). Model artifacts are in `models/`
(tracked via Git LFS). Supporting metric files are in `reports/`.
