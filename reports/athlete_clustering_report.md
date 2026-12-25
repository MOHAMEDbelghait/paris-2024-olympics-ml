# Athlete Clustering — Experiment Report (Task 12.1)

**Notebook:** `notebooks/07_athlete_clustering.ipynb`
**Data:** `data/processed/ml_dataset.parquet` (11,113 athlete-level rows, Paris 2024)
**Question:** Can Paris 2024 athletes be grouped into meaningful profiles from physical and demographic characteristics alone?

## 1. Feature selection and leakage control

Clustering features were restricted to **age** (years at the 2024-07-26 reference date), **height** (cm), and **gender**. Medal status, medal type, medal count, and country/NOC were **never used to construct clusters** — medalist share appears only as post-hoc description. Weight was excluded (~97% missing). Age outliers (12.0–69.7 years) were preserved and flagged by the existing `age_outlier` indicator from `ml_dataset`.

Preprocessing: `StandardScaler` on age and height (essential — Euclidean distance is dominated by the larger-scale feature otherwise); gender one-hot encoded. A `sklearn Pipeline` guarantees identical transforms at predict time.

## 2. Approaches compared

| Approach | Features | n athletes | Purpose |
|---|---|---|---|
| A | age + height | 5,078 | baseline, no categorical |
| B | age + height + gender | 5,078 | primary model |
| C | age only | 11,113 | full-population reference |

Only **5,078 athletes (45.7%)** have both age and height — a major selection-bias caveat (medal rate in the complete subset is 17.1% vs 18.5% overall). Approach C uses all athletes as a sanity baseline.

## 3. Algorithms and K selection

- **K-Means** (K = 2–6, `random_state=42`) — elbow curve + silhouette + inertia.
- **Agglomerative (Ward)** on Approach B — silhouette comparison (see `fig_cluster_silhouette_compare.png`).

Silhouette scores on Approach B were nearly flat: **K=2 → 0.341, K=3 → 0.335, K=4 → 0.322, K=5 → 0.31x**. K=2 scored highest but produced a near-degenerate split (89.7% female / mean height 170 cm vs 8.2% female / 188 cm) — essentially a gender dichotomy, not informative athlete profiles. **K=3 was selected** as the best interpretability/quality trade-off: silhouette within 0.006 of the maximum, non-degenerate cluster sizes, and profiles that separate on age, stature, and gender composition.

## 4. Final clusters (Approach B, K=3)

| Cluster | n | % of sample | Mean age | Mean height | % female | Medalist % | Top disciplines |
|---|---|---|---|---|---|---|---|
| 0 | 2,097 | 41.3% | 27.0 | 169.2 cm | 95.9% | 15.8% | Athletics 43.5%, Football 11.1%, Rugby Sevens 7.6% |
| 1 | 1,786 | 35.2% | 24.0 | 184.4 cm | 10.6% | 16.0% | Athletics 40.1%, Football 16.5%, Volleyball 6.4% |
| 2 | 1,195 | 23.5% | 32.4 | 188.0 cm | 22.7% | 21.0% | Athletics 30.1%, Handball 12.6%, Volleyball 12.2% |

**Descriptive names (post-hoc):**
- **Cluster 0 — "Younger, smaller-stature female-dominated group"** (mostly female, ~27 y, ~169 cm)
- **Cluster 1 — "Younger, taller male-dominated group"** (mostly male, ~24 y, ~184 cm)
- **Cluster 2 — "Older, tallest mixed group"** (~32 y, ~188 cm, more balanced gender, highest medal share 21.0%)

PCA (visualisation only) explains 48.9% + 39.8% = **88.7%** of variance in 2D; distances in the plot are compressed. Discipline composition is dominated by Athletics/Football in all clusters — the top-3 listing is weakly discriminative and is reported for honesty, not as a finding.

## 5. Outputs

- `reports/athlete_cluster_assignments.csv` — per-athlete cluster labels for the 5,078 complete cases
- `reports/athlete_cluster_profiles.csv` — profile summary table
- `reports/athlete_cluster_metrics.json` — scan metrics, selected K, cluster sizes, PCA variance
- `reports/figures/fig_cluster_{k_selection,pca,silhouette_compare,sizes}.png`

## 6. Limitations

- **Selection bias:** 54% of athletes lack height; the clustered population is not representative (lower medal rate than full roster).
- **Gender dominates:** with one-hot gender + scaled height, clusters largely re-discover sex differences in stature — scientifically unsurprising, of limited novel insight.
- **Single edition, small feature set:** 3 features cannot capture sport-specific physique (a gymnast and a rower with equal age/height cluster together).
- **Discipline was not clustered** — one-hot over 45 disciplines would be sparse and was judged unjustified; noted as future work.
- **K choice is interpretive:** silhouette differences between K=2–4 are <0.03; K=3 was chosen for readable profiles, and K=4 (further age split) is a defensible alternative.
- **Clusters are statistical groupings**, not official athlete categories, and say nothing about performance (medal % is descriptive only).
- Results are sensitive to scaling choices and the complete-case restriction.

## 7. Reproducibility

Notebook runs top-to-bottom from a clean kernel using only pandas/numpy/matplotlib/seaborn/scikit-learn (all already in `.venv`). Fixed `random_state=42` for K-Means; deterministic Agglomerative (Ward). All figures and CSV/JSON outputs regenerate on execution.
