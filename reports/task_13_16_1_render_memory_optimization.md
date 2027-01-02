# Task 13.16.1 — Render Memory Optimization: Baselines, Audit & Compact RF Search

**Branch:** `feature/render-memory-optimization` (from `origin/dev` @ `89a1c00`)
**Date:** 2025 (session)
**Scope:** Measure memory, audit the app, search for a smaller Model A Random
Forest, and apply only safe application optimizations. Original model
artifacts untouched. No Render/config changes. No deployment.

---

## 1. Baseline memory measurements (Windows, `.venv` Python 3.13, psutil RSS)

Measured with `measure_stages.py` (RSS = resident set size; `peak_wset` =
peak working set):

| Stage | RSS (MB) | Δ (MB) |
|---|---:|---:|
| 1. Python startup | 19.2 | — |
| 2a. + `import gradio` | 155.3 | +136 |
| 2b. + app module imports | 157.6 | +2 |
| 3. Dashboard build (`build_dashboard()`) | 245.7 | +88 |
| 4b. + datasets loaded (all parquet) | 250.3 | +5 |
| 5. Model B load + predict | 315.3 | +65 |
| 6+7. Model A load + predict | 423.2 | +108 |
| 8. +5 repeated Model A predicts | 423.3 | ~0 |
| **peak working set** | **511.8** | — |

**Interpretation.** The process sits at ~424 MB RSS and peaks at ~512 MB —
essentially *on* Render Free's 512 MB ceiling, which explains the observed OOM
on Model A inference. Cost drivers, in order:

1. **Gradio import: ~136 MB** — fixed, unavoidable.
2. **Dashboard/Blocks construction: ~88 MB** — fixed UI cost.
3. **sklearn + Model B pipeline: ~65 MB** — fixed once any model loads.
4. **Model A RF (200 trees): ~108 MB resident** — the only compressible term.

Windows numbers are directional, not a guarantee of Render's cgroup accounting,
but the margin is clearly ~zero.

## 2. Application memory audit

Files inspected: `app.py`, `app/dashboard.py`, `app/charts.py`,
`app/data.py`, `app/experiments.py`, `app/models.py`, `app/monitoring.py`.

**Already good (no change needed):**

- Models are genuinely lazy: `models._cache` loads each joblib once, on first
  use; Model B and A never duplicate.
- All parquet datasets load once into `data._cache`; filters return slices,
  not copies of the full frames.
- `experiments.py` caches all report CSVs.
- Monitoring is bounded (500-event deque), W&B init is lazy and off by
  default, no background threads beyond a daemon sampler.
- No matplotlib/seaborn/PyTorch imports anywhere in `app/` — pure
  pandas/plotly/sklearn.
- No gunicorn worker multiplication: `demo.launch()` is a single process;
  `WEB_CONCURRENCY` is not consulted by Gradio's embedded server, so setting
  it would have **no effect** (verified: no worker-spawning code path).

**Findings:**

1. **Model A loads eagerly on every page view.** `dashboard.py:925` runs
   `demo.load(_ml_importance, inputs=[model_dd])` with `model_dd` defaulting
   to `"a"`, so the 96 MB RF is deserialized for every visitor even if they
   never open the predict form. This is the proximate OOM trigger on Render.
   *Not changed* — removing the auto-rendered importance chart would reduce
   functionality; the real fix is a smaller model (below).
2. **Uncached static CSV reads per render.** `geo_map()` re-read two CSVs and
   re-joined on every dashboard update; `medals_geo()` re-merged the awards
   frame every render; `venue_coordinates()` re-read its CSV on every map
   render. Small individually, but pure waste — fixed (see §4).
3. **No unsafe copies found.** `schedule_sessions()` already `.copy()`s before
   adding `venue_c`; masks are transient boolean series.

## 3. Random Forest experiments — `notebooks/09_render_memory_optimization.ipynb`

All training/evaluation inside the notebook, on the **exact** notebook-05
recipe: `ml_dataset.parquet`, target `won_medal`, Set-B features (10, incl.
`country_code`), same ColumnTransformer (median-impute + StandardScaler for
numerics, OneHotEncoder for categoricals), stratified 80/20 split
(`random_state=42`), OOF 5-fold StratifiedKFold F1-threshold, and 5-fold
GroupKFold by `country_code` for grouped PR-AUC. Test set used only for final
scoring — no test-set tuning.

Sanity check: `baseline_200` (identical hyperparameters) reproduced the
shipped Model A's test PR-AUC **exactly** (0.7464) — methodology verified.

| candidate | trees | depth | leaf | artifact MB | fit s | load s | predict s | test PR-AUC | test F1 | test recall | GKF PR-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline_200 | 200 | — | 1 | 68.5 | 0.9 | 0.17 | 0.083 | **0.7464** | 0.6807 | 0.6302 | 0.2121 |
| rf_100 | 100 | — | 1 | 34.3 | 0.6 | 0.10 | 0.063 | 0.7421 | 0.6762 | 0.6302 | **0.2126** |
| rf_75 | 75 | — | 1 | 25.7 | 0.4 | 0.07 | 0.045 | 0.7399 | 0.6710 | 0.6253 | 0.2125 |
| rf_50 | 50 | — | 1 | 17.1 | 0.3 | 0.07 | 0.065 | 0.7379 | 0.6762 | 0.6326 | 0.2092 |
| rf_100_d15 | 100 | 15 | 1 | 3.7 | 0.5 | 0.05 | 0.063 | 0.6502 | 0.6085 | 0.6277 | 0.2259 |
| rf_50_d15 | 50 | 15 | 1 | 1.9 | 0.3 | 0.05 | 0.043 | 0.6369 | 0.5905 | 0.6350 | 0.2349 |
| rf_100_leaf2 | 100 | — | 2 | 8.1 | 0.4 | 0.04 | 0.062 | 0.7309 | 0.6819 | 0.6521 | 0.2285 |
| rf_50_leaf2 | 50 | — | 2 | 4.0 | 0.3 | 0.04 | 0.042 | 0.7250 | 0.6735 | 0.6423 | 0.2281 |
| rf_50_d10_leaf2 | 50 | 10 | 2 | 0.5 | 0.2 | 0.02 | 0.042 | 0.5190 | 0.4976 | 0.6423 | 0.2307 |

Peak RSS sampled during fit/predict (notebook process, includes sklearn):
baseline predict peak 383 MB vs rf_50 282 MB vs rf_100_d15 254 MB — roughly
proportional to tree count.

**vs baseline (Δ):**

| candidate | size Δ | test PR-AUC Δ | test F1 Δ | GKF PR-AUC Δ |
|---|---:|---:|---:|---:|
| rf_100 | −50.0% | −0.0043 | −0.0045 | **+0.0005** |
| rf_50 | −75.0% | −0.0085 | −0.0045 | −0.0029 |
| rf_75 | −62.5% | −0.0065 | −0.0097 | +0.0004 |
| rf_50_leaf2 | −94.2% | −0.0214 | −0.0072 | +0.0160 |
| rf_100_d15 | −94.6% | −0.0962 | −0.0722 | +0.0138 |

### Reading the table honestly

- **Depth caps are rejected.** `max_depth ≤ 15` produces tiny artifacts but
  loses 0.10–0.23 test PR-AUC — unacceptable for a known-country profiler.
- **`min_samples_leaf=2`** halves artifact size again but costs ~0.02 PR-AUC;
  defensible only if RAM still doesn't fit.
- **Simply fewer trees is the sweet spot.** `rf_100` halves the artifact and
  RAM contribution for a 0.004 PR-AUC cost, and its NOC-grouped PR-AUC is
  *equal* to baseline. `rf_50` quarters it for ~0.009.
- **Grouped-by-NOC PR-AUC (~0.21) is uniformly low** — Model A memorizes
  training NOCs by design (documented limitation). Small forests do not make
  this meaningfully worse; depth-capped ones look "better" grouped only
  because they underfit the country signal entirely.

## 4. Serialization / inference investigation (Phase 5)

- **Joblib compression = disk only.** Probe: compress=0 → 4.52 MB file,
  compress=3 → 1.08 MB, but peak load RSS 254.5 → 258.4 MB (no saving, slight
  cost). Compression cannot help the 512 MB budget.
- **`mmap_mode='r'` does not help this pipeline.** Tested on the shipped
  artifact directly: plain load settled at ~228 MB RSS; mmap load ~227 MB —
  the forest's arrays are not a single mappable blob, and prediction paged
  RSS up to ~295 MB regardless. Not adopted.
- **Prediction-time arrays are already minimal**: single-row `predict_proba`
  on the 1-row feature frame; no batching changes needed. Repeated predicts
  showed zero RSS growth (423.2 → 423.3 MB over 5 calls).
- The shipped `random_forest_known_country.joblib` is 96.2 MB on disk vs 68.5 MB
  for an identically-configured retrain — a pickle-format/version artifact
  difference; both deserialize to the same in-RAM forest. Size comparisons in
  §3 are internally consistent.

## 5. Changes implemented (safe optimizations only)

`app/data.py` — three static reference loaders now cache their results instead
of re-reading/re-computing on every dashboard render:

- `geo_map()` — was 2 CSV reads + join per render → now once.
- `medals_geo()` — was a full medals×geo merge per render → now once
  (callers only filter/read; verified no mutation paths).
- `venue_coordinates()` — was a CSV read per map render → now once.

Effect: removes repeated per-render allocations/CPU. Peak RSS unchanged
(423.3 MB, peak_wset 511.8 MB — measured post-change) because these tables
were already small; the win is steady-state efficiency, not peak memory.

**Deliberately not changed:**

- Model A eager load via `demo.load(_ml_importance)` — removing it would
  degrade the UI (empty importance chart until interaction). Revisit only if
  a smaller model still doesn't fit.
- `WEB_CONCURRENCY=1` — Gradio's embedded server ignores it; no effect.
- No model replacement — per task scope, candidates stay experimental.
- No Render config, no dependency, no notebook-05 artifact changes.

## 6. Testing

- `python -m app.smoke_test` → **all pass** (post-change).
- Cache identity checks: `geo_map`/`medals_geo`/`venue_coordinates` return the
  same object across calls ✅
- Model A + B `predict()` ×5 repeated → stable probabilities, no RSS growth ✅
- `importance("a")`/`importance("b")` → 261 / 56 features ✅
- `measure_stages.py` re-run post-change → identical peak (511.8 MB wset) ✅
- `git diff --check` → clean ✅
- **Render Free compatibility is NOT claimed** — Windows RSS ≠ cgroup
  accounting; requires a real Render deploy test (follow-up task).

## 7. Recommendation

| Option | Artifact | Est. RAM saved | Test PR-AUC cost | Verdict |
|---|---:|---:|---:|---|
| Keep 200-tree baseline | 96 MB file / ~108 MB RSS | — | — | OOMs on Render today |
| **`rf_100`** | ~50 MB file / ~55 MB RSS | **~50 MB** | −0.004 | **Recommended first swap** |
| `rf_50` | ~25 MB file / ~27 MB RSS | **~80 MB** | −0.009 | Fallback if rf_100 insufficient |
| `rf_50_leaf2` | ~4 MB file | ~100 MB | −0.021 | Last resort |

Even `rf_100` alone may not close a ~0 gap to 512 MB on Render (peak was
511.8 MB *before* any saving, and Linux/Render accounting differs). A
follow-up task should: (a) promote `rf_100` through the same OOF-threshold +
metadata pipeline into a *new* artifact (originals preserved), (b) point
`models.py` at it behind the existing "a" key or a config flag, (c) deploy to
Render and measure real cgroup peak, (d) only then consider `rf_50`/leaf
variants or deferring the eager importance load.

## 8. Files

- `notebooks/09_render_memory_optimization.ipynb` — full experiment notebook
  (executed, outputs embedded).
- `make_nb09.py` — notebook generator (reproducibility, same pattern as
  `make_nb07.py`/`make_nb08.py`).
- `app/data.py` — caching optimization.
- `.gitignore` — added `models/experiments/` (candidate artifacts are
  multi-MB binaries; metrics/sizes are recorded here and in the notebook CSV).
- `models/experiments/render_memory/` — 9 candidate `.joblib` files +
  `experiment_results.csv` (local only, git-ignored).
- Original `models/random_forest_known_country.joblib` and
  `logistic_regression_unseen_country.joblib` — **untouched** (verified:
  still the shipped artifacts, Model A metrics reproduce exactly).
