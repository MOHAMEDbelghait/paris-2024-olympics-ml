# Task 13.16.5 — Interactive Country Medal Regression: Implementation

**Branch:** `feature/render-memory-optimization` · **Base:** `5407a41`
**Status:** implemented + tested locally; not deployed, not merged.

---

## 1. What was built

Real model inference for the Country Medal Regression tab: pick any of the
**206 participating NOCs**, choose between two persisted RF variants, and get
an estimated Paris 2024 medal total beside the official result — with the
exact 7 delegation features echoed read-only.

## 2. Notebook — `notebooks/11_country_regression_inference.ipynb`

Executed under `seds-venv` (sklearn 1.10.0, Python 3.13.16). Reproduces
notebook 08 **exactly** — verified: identical test metrics and CV scores.

| variant | test R² | test MAE | test RMSE | CV R² (orig. scale) |
|---|---:|---:|---:|---:|
| plain RF-200 | 0.692 | 3.835 | 9.002 | **0.709** |
| log1p RF-200 | **0.778** | 3.218 | 7.645 | 0.543 |

The test/CV discrepancy is documented in the notebook, metadata JSON, and UI.
Artifacts fit on the **164-NOC training partition only**; the 42 held-out
test NOCs remain genuinely out-of-sample (partition lists stored in
`country_regressor_metadata.json` and surfaced per prediction).

**Artifacts:**

| file | size |
|---|---:|
| `models/country_regressor_plain.joblib` | 1.87 MB |
| `models/country_regressor_log1p.joblib` | 1.93 MB |
| `models/country_regressor_metadata.json` | 6.5 KB |

Sanity predictions (verified): USA plain 102.57 vs actual 126 (train,
in-sample); FRA plain 97.52 vs 64 (held-out test); AFG zero-medal → ~0.

## 3. `app/regmodel.py` (new, ~160 lines)

- Lazy per-variant `joblib.load` + filename-keyed cache (same pattern as
  `models.py`).
- `_build_country_index()`: all 206 NOCs → real features via the identical
  nb08 aggregation (`n_unique_json` on disciplines/events JSON, gender
  counts, mean age, pct_female), reusing `data.athletes()` /
  `data.medals_total()` caches — **no dataset duplication**.
- `predict(noc, variant)`: validates NOC, checks feature finiteness (no
  silent imputation — errors are returned, not guessed), applies `expm1`
  for log1p, returns raw + clamped estimate, actual total, difference,
  feature dict, partition label, and model metrics.
- **Negative estimates:** `raw_estimate` is preserved and `negative_raw`
  flagged; UI clamps display at 0 *and shows the raw value* — nothing hidden.

## 4. Dashboard integration (`app/dashboard.py`)

New "Try it" block at the top of the Country Medal Regression tab:
NOC dropdown (label shows name + actual medal count), variant dropdown
(plain default / log1p), Predict button → result card (estimate, official
total, difference, partition badge, test/CV R², honesty notes) + read-only
7-feature table. Independent of global filters — stated in the caption.
All pre-existing regression charts/tables untouched.

## 5. Tests — `app/smoke_test.py` (+5 checks, items 58–62)

- Both artifacts load; cache holds exactly the two regressor files
- 206 options; USA/FRA/AFG inference finite; actuals correct
  (USA=126 train, FRA=64 held-out test, AFG=0)
- Feature order == `FEATURE_COLS`; aggregation verified
  (`pct_female == 328/619`, `n_events > n_disciplines`)
- `_reg_predict` callback: HTML card contents, feature table, bad-NOC error
  path, log1p partition labeling
- Classification (Model B predict) + `experiments.missing_report() == []`
  regression artifacts unaffected
- **`python -m app.smoke_test` → all pass**, also under
  `MODEL_A_VARIANT=compact` ✅

## 6. Memory impact

Both regressors warm-loaded: **+~18 MB RSS** (15.3 plain + 2.9 log1p) on top
of an already-warm process; lazy — only loads on first Predict click.
Negligible vs the 512 MB budget; fully compatible with
`MODEL_A_VARIANT=compact`.

## 7. Limitations (surfaced in UI + metadata)

- Estimates Paris 2024 totals from Paris 2024 delegation data — **not a
  forecast** for future Games; stated in every result card.
- Train-partition predictions are in-sample (labeled as such); only the 42
  test NOCs are genuine out-of-sample estimates.
- 114/206 zero-medal NOCs → uncertain estimates for small delegations.
- log1p variant exposed as a choice with its CV weakness documented — no
  test-set-selected "winner" is declared.
- Feature importance remains associational, not causal.

## 8. Files

**New:** `notebooks/11_country_regression_inference.ipynb`, `make_nb11.py`,
`app/regmodel.py`, `models/country_regressor_{plain,log1p}.joblib`,
`models/country_regressor_metadata.json`, this report,
`reports/task_13_16_4_regression_interaction_audit.md` (prior audit, now
included).

**Modified:** `app/dashboard.py` (import, `_reg_predict`, UI block, wiring),
`app/smoke_test.py` (checks 58–62).

**Deviations:** none from spec. `render.yaml`, `dev`, `main`, classification
models, clustering, and all existing regression artifacts untouched.
