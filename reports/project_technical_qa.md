# Project Technical Q&A — Oral Defense Practice

30 questions with short, honest answers. Grouped by theme. All numbers
verified against `reports/` and `models/model_metadata.json`.

---

## A. General / project framing

**1. What did you build?**
An end-to-end ML analytics project on the Paris 2024 Olympics dataset: a
reproducible data pipeline, three classical-ML experiments (medalist
classification, athlete clustering, country medal regression), W&B
experiment tracking, and a single Gradio dashboard.

**2. Why the Olympics dataset?**
It's realistic and messy — 11 tables, inconsistent keys, team-event medal
ambiguity, heavy missing data. It forces honest engineering rather than a
clean textbook exercise.

**3. What was the hardest part?**
Not the models — the **evaluation honesty**. A random train/test split
makes the RF look great (PR-AUC 0.746) but GroupKFold by NOC exposes that it
mostly memorized countries (0.212). Deciding to report both numbers was the
key methodological choice.

**4. Why classical ML and not deep learning?**
Tabular data with ~11k rows; interpretability matters for a defense;
scikit-learn pipelines are reproducible and auditable. Deep learning would
add complexity without evidence of benefit.

**5. Is this a production system?**
No — it's an academic analytics dashboard. No live inference service, no
monitoring. The W&B inference log is a demo, not production telemetry.

---

## B. Data & preprocessing

**6. Where did the data come from?**
Kaggle dataset "Paris 2024 Olympic Summer Games" by piterfm, CC BY-NC-SA
4.0 (verified via the Kaggle API). Raw CSVs are gitignored; processed
parquet tables are committed.

**7. How many tables and which mattered most?**
11 tables. `athletes` (11,113 rows) is the spine; `medallists` defines the
label; `medals`/`medals_total` for awards/standings; `events`,
`schedules`, `venues`, `nocs` for context.

**8. What was the biggest data-quality issue?**
Two medal counts disagree: `medals.csv` has 1,044 rows but official
`medals_total` sums to 1,043 — traced to one row with `medal_code = NaN`
(Indonesia badminton bronze). We kept both, disclosed the discrepancy,
and used the official standings as the regression target.

**9. What are the 47 ambiguous medal rows?**
`medallists` rows with `is_medallist=False` but a medal type — all
team-event squad members (relays, equestrian teams). We count them as
medalists (Option A) because they were part of a medal-winning squad.

**10. Why not just trust `is_medallist`?**
It would mislabel 41 athletes who only appear via those squad rows — real
medal winners. Option A is the more faithful label; Option B was kept as a
sensitivity check (results in `model_comparison.md`). Verified counts:
Option A = 2,054 positives (18.5%), Option B (`is_medallist=True`) =
**2,013 positives (18.1%)** — the 47 ambiguous rows span only 41 distinct
athletes, so 2,054 − 2,013 = 41.

**11. How did you handle missing data?**
Height: keep NaN + `height_missing` flag, median-imputed inside the
pipeline fitted on train only. Weight: 97% missing → dropped entirely.
`n_events`: NaN + flag. No rows dropped, no values invented.

**12. What is data leakage and did you avoid it?**
Leakage = letting information unavailable at prediction time influence
training. We excluded all medal/result/schedule columns from features,
fitted preprocessors on train only, and flagged `n_events` as a borderline
opportunity proxy. Residual risk: `n_events` correlates with opportunity.

**13. Why does `country` vs `nationality` matter?**
They differ in 189 rows — NOC representation vs citizenship. Mixing them
corrupts country-level analysis; we always filter on `country_code`.

**14. Why keep the raw data unchanged?**
Reproducibility and auditability — every transformation is an explicit,
reviewable pipeline step in `src/`, not a silent edit.

---

## C. Classification experiment

**15. Why Random Forest?**
It was the best performer on the honest metric (test PR-AUC 0.746) among
LR/DT/RF, handles mixed categorical features via one-hot encoding, and
provides feature importances. We didn't pick it blindly — all three were
compared on the same split.

**16. What is class imbalance and why does it matter?**
Only 18.5% of athletes won medals. Accuracy is misleading (a "predict all
negative" model gets 81.5%). We used PR-AUC and F1, and `class_weight`
settings, instead.

**17. Precision vs recall — what's the difference?**
Precision = of predicted medalists, how many actually won. Recall = of
actual medalists, how many we caught. At 18.5% positives you can't have
both high; we chose thresholds on out-of-fold F1, not accuracy.

**18. Why is PR-AUC better than ROC-AUC here?**
With heavy imbalance, ROC-AUC looks optimistic because true negatives
dominate. PR-AUC focuses on the positive class — the thing we care about.

**19. Why did Model A collapse on unseen countries?**
`country_code` was its top feature (importance 0.39). Random splits share
NOCs between train and test, so it memorized "USA athletes medal". Grouped
validation removes whole NOCs → PR-AUC 0.746 → 0.212. That's country
memorization, not generalization.

**20. Why does Model B exclude country?**
Deliberate ablation: to measure country-independent generalization. It
scores lower on random test (0.309 vs 0.746) but holds up on unseen NOCs
(0.246 vs 0.212) — the honest trade-off.

**21. Why grouped cross-validation?**
Random splits leak group information — athletes from the same country in
both sets. GroupKFold by `country_code` simulates deploying on a country
the model never saw. It's the stricter, more honest evaluation.

**22. Are the probabilities calibrated?**
No — they're ranking scores, not "70% chance" statements. We never claim
calibration; the UI labels them "estimated probability in the Paris 2024
training context".

**23. What does the threshold do?**
Binary predictions need a cutoff on the probability. We picked it on
**train out-of-fold F1** — Model A: 0.40, Model B: 0.50 — never on test,
avoiding threshold overfitting.

---

## D. Clustering experiment

**24. What is clustering and why no target?**
Unsupervised learning finds structure without labels. We asked: do athletes
form natural physical/demographic groups? No medal data was used to build
clusters — only to describe them afterward.

**25. Why StandardScaler?**
K-Means uses Euclidean distance; raw age (~27) and height (~179) are on
different scales, so height would dominate. Scaling puts them
comparable — essential, not cosmetic.

**26. What does the silhouette score measure?**
How similar a point is to its own cluster vs the nearest other cluster.
Ranges −1 to 1; higher = better separated. Ours were ~0.33 — modest but
real structure.

**27. Why K=3 when K=2 scored higher?**
K=2's silhouette (0.341) was only 0.006 above K=3 (0.335), but K=2 was
degenerate — it just split on gender (89.7% female vs 8.2%). K=3 gives
interpretable age/height/gender profiles; the small score sacrifice was
worth it.

**28. What do the three clusters represent?**
Cluster 0: younger, smaller-stature, 95.9% female (n=2,097). Cluster 1:
younger, taller, 89.4% male (n=1,786). Cluster 2: older, tallest, mixed
gender, highest medal share 21.0% (n=1,195). Honest caveat: they largely
re-discover sex differences in stature.

**29. What does PCA do here?**
Reduces the 3+ dimensional scaled feature space to 2D for the scatter
plot. First two components explain 88.7% of variance — good for
visualization, but distances in the plot are compressed.

**30. Why only 5,078 athletes?**
Clustering needs complete age+height; 54% lack height → selection bias
(medal rate 17.1% vs 18.5%). Disclosed, not hidden. Approach C (age-only,
n=11,113) was run as a full-population sanity baseline.

---

## E. Regression experiment

**31. Regression vs classification?**
Classification predicts a category (medalist yes/no); regression predicts
a number. Country medal total is a count 0–126 → regression.

**32. Why 206 countries and not just medal winners?**
Task 12.2.1 correction: the first version used only the 92 medal-winning
NOCs, which biased the task. All 206 participating NOCs belong in the
population — 92 positive + 114 zero-medal. Σ Total = 1,043 preserved.

**33. Why include zero-medal countries?**
Because most participants win nothing — excluding them would make the
task artificially easy and unrepresentative. Including them is honest but
makes the target zero-inflated (median = 0).

**34. Why a DummyRegressor?**
Baseline sanity check: "always predict the mean". If real models can't
beat it, there's no signal. Ours clearly do (CV R² +0.70 vs −0.03).

**35. What does R² mean?**
Fraction of variance explained vs predicting the mean. R²=0.70 → 70%
better than dummy; negative → worse than dummy. On test, RF-log1p hit
0.778.

**36. Why log1p the target?**
Medal counts are skewed (0 to 126). log1p compresses the range so the
model isn't dominated by USA/CHN outliers; predictions are back-transformed
with expm1 — all reported metrics are on the original scale.

**37. Why are CV and test numbers different?**
CV is pooled out-of-fold predictions on the 164 training NOCs (more data,
but each fold sees less); test is one held-out set of 42 NOCs. Per-fold R²
is unstable (−2.77 to +0.78) because one unusual NOC can wreck a fold —
the pooled figure is more reliable.

**38. Is the regression a forecasting model?**
No — features and medal totals come from the same edition, so it's
**explanatory**, not predictive of future Games. It answers "what
associates with medal totals in Paris 2024", nothing more.

**39. What drives medal totals?**
Delegation size and program breadth: `n_events` (0.26), `n_female` (0.22),
`n_athletes` (0.19) top the RF importance. These proxy national resources
and qualification systems — associations, not causation.

---

## F. Dashboard, W&B, deployment

**40. How does the dashboard get its data?**
It reads committed `data/processed/*.parquet` + `data/external/` reference
files and saved `reports/`/`models/` artifacts. It never retrains or
refetches — fast, reproducible, no API keys needed.

**41. Why do clustering/regression sections ignore the filters?**
They're static saved-experiment viewers (by design — no retraining in the
dashboard). This is stated on-screen; only classification is interactive.

**42. Why W&B?**
Course requirement + genuine value: every run, sweep, and artifact is
durable and shareable. We tracked 6 baseline runs, a 10-trial sweep, a
dataset artifact, and two model artifacts with lineage.

**43. Is the W&B registry verified?**
Yes — verified by live API audit and artifact-publication runs.
Registry `model-registry` (org `belghaitmohamed1-ooooooooooozyy-org`)
contains five collections:

| Collection | Version | Aliases | Model |
|---|---|---|---|
| `athlete-medal-rf-known-country` | v1 | `latest`, `production` | compact 100-tree Model A (matches production) |
| `athlete-medal-rf-known-country` | v0 | `baseline-200-tree` | original 200-tree Model A (historical) |
| `athlete-medal-logreg-unseen-country` | v0 | `latest`, `production` | Model B |
| `country-medal-regressor-plain` | v0 | `latest`, `bundled-in-render-app` | plain medal regression |
| `country-medal-regressor-log1p` | v0 | `latest`, `bundled-in-render-app` | log1p medal regression |

All registered `.joblib` files were verified byte-identical (SHA-256) to
the production repo files. **Important:** the production Gradio app loads
models bundled via Git LFS (`MODEL_A_VARIANT=compact` selects the 100-tree
file); it does **not** fetch from Registry — aliases are lifecycle
metadata only, not a deployment mechanism.

**44. How is this deployed publicly?**
Live on Render Free:
<https://paris-2024-olympics-ml-2.onrender.com/> — service
`paris-2024-olympics-ml-2`, branch `main`, start `python app.py`, with
`MODEL_A_VARIANT=compact` required to keep Model A within the 512 MB
instance limit. A Hugging Face Space remains a documented alternative;
temporary Gradio `share=True` links were also used during development.

**45. What are the project's biggest weaknesses?**
Single edition (no temporal validation), 54% missing height, country
memorization in Model A, clusters ≈ gender/stature, n=206 zero-inflated
regression, approximate venue coordinates, static ML dashboard sections,
unverified W&B registry. Each has a realistic improvement listed in the
presentation guide §7.

**46. What would you do with more time?**
Multi-edition data for temporal validation, sport-specific clustering,
hurdle model for zero-inflated regression, survey-grade venue coordinates,
and filter-aware aggregation in the ML sections.

**47. How do I reproduce everything?**
`pip install -r requirements.txt` → `python src/run_pipeline.py` (needs raw
Kaggle CSVs) → run notebooks → `python app.py`. Processed data is committed
so the dashboard runs on a fresh clone immediately.

**48. Why Git LFS?**
The Random Forest model is 96 MB — over GitHub's 50 MB warning and close
to the 100 MB hard limit. LFS stores it properly; both joblibs are LFS
pointers.

**49. Licensing — can you redistribute the data?**
Kaggle data is CC BY-NC-SA 4.0: non-commercial + share-alike. Our
processed derivatives carry the same license; `DATA_SOURCES_AND_LICENSES.md`
documents it. IOC reference pages carry copyright notices; venue
coordinates carry OSM/ODbL + Wikidata attribution (also shown in-app).

**50. What's the single most important takeaway?**
Honest evaluation matters more than headline metrics. The RF's 0.746 test
PR-AUC is real but partly memorization; the grouped 0.212 tells the truth.
We reported both rather than cherry-picking.

---

### Rapid-fire numbers to have memorized
- 11,113 athletes · 18.5% medalists (2,054) · 206 NOCs · Σ medals 1,043
- Model A: thr 0.40, test PR-AUC 0.746 / grouped 0.212
- Model B: thr 0.50, test PR-AUC 0.309 / grouped 0.246
- Clusters: K=3, silhouette 0.335, n=5,078, PCA 88.7%
- Regression: RF-log1p test R² 0.778, CV R² ≈ +0.70, Dummy ≈ 0
