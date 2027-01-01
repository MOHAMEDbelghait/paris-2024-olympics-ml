# Task 13.16.4 — Audit & Plan: Interactive Country Medal Regression

**Branch:** `feature/render-memory-optimization` @ `5407a41` · clean tree
**Status:** AUDIT ONLY — nothing implemented, nothing committed.

---

## 1. Files inspected

- `notebooks/08_country_medal_regression.ipynb` (full source, all code cells)
- `reports/country_regression_{metrics,cv}.json`,
  `country_regression_{predictions,coefficients,feature_importance}.csv`,
  `country_medal_regression_report.md`
- `app/experiments.py`, `app/dashboard.py` (regression section ~L540–680,
  UI ~L843–879), `app/charts.py` (regression figure builders),
  `app/data.py`, `app/models.py`
- `models/` directory listing — **no regression artifact exists**

## 2. What the regression model actually is (verified from source)

**Target:** `Total` medals per NOC from `medals_total.parquet` (official Paris
2024 standings, 1,043 awards). Population = **all 206 participating NOCs** —
92 medal winners + 114 verified zero-medal delegations (Task 12.2.1 fix;
zeros are real observations, not imputed).

**Features (7, all numeric, all derived — none user-supplied):**

| feature | definition (from `athletes.parquet` groupby) |
|---|---|
| `n_athletes` | delegation size |
| `n_female` / `n_male` | gender counts |
| `pct_female` | n_female / n_athletes |
| `mean_age` | mean `age_years` (NaN-skipped) |
| `n_disciplines` | distinct items in `disciplines` JSON lists |
| `n_events` | distinct items in `events` JSON lists |

**Models trained (in-memory only, notebook 08):** Dummy(mean),
LinearRegression(+StandardScaler), RandomForest-200 plain, RandomForest-200
on `log1p(Total)` with `expm1` back-transform. Split: stratified? No —
plain `train_test_split(test_size=0.2, random_state=42)` on 206 rows
(~165 train / ~41 test). CV: 5-fold on train, scored on original scale.

**Test-set results:** log1p-RF best (R² 0.778, MAE 3.22), plain RF R² 0.692,
Linear 0.696, Dummy −0.057. **CV R²:** plain RF 0.709, Linear 0.704,
**log1p-RF only 0.543** — the test winner is notably weaker under CV.

## 3. Current inference capability — the key finding

**There is no live regression inference today.** Notebook 08 trains models
in memory and saves only CSVs/PNGs/JSON — no `.joblib` artifact exists in
`models/` or anywhere. The dashboard's regression tab displays:

- saved test-set metrics/CV JSONs,
- `country_regression_predictions.csv` — predictions for the **~41 test
  NOCs only**, per model,
- static PNG figures and coefficient/importance CSVs.

So "interactive regression" requires **persisting a model artifact first** —
that is new work (a training notebook + a saved pipeline), not just UI.

## 4. What interactive inference can honestly support

**Supported (recommended): NOC selector → estimate vs actual.**

Pick any of the 206 NOCs → compute that delegation's real 7 features with
the *same aggregation code* as notebook 08 → run the persisted model →
display estimate alongside the official `Total`. This is honest: inputs are
real observed delegation characteristics, output is a model estimate for
Paris 2024, explicitly compared to the official result. Works for all 206
NOCs (including zero-medal ones — good demo of the zero-inflation problem).

**Not recommended: free numeric sliders / arbitrary inputs.**

The 7 features are delegation aggregates; arbitrary values are
counterfactuals with no grounding in any real delegation (e.g. "n_events=15,
n_athletes=400" describes no actual Olympic team). Presenting model output
for invented inputs would invite exactly the misleading-forecast
interpretation the project works to avoid. If a "what-if" mode is wanted
later, it needs heavy caveats and is out of scope for v1.

**Model choice caveat (decision needed):** notebook 08 selected its "best"
model by test R² — a mild test-set-selection smell. For the interactive
artifact I'd persist **both RF variants** (plain + log1p, both ~tiny on
206×7 data) and let the user pick, mirroring the existing model dropdown —
or persist only plain RF for CV-honesty. Recommend both, labeled clearly.

## 5. Recommended UI design

Inside the existing **Country Medal Regression** tab (ML section), add a
compact block *above* the static analysis (or below the limitations note —
placement TBD):

```
### Try it — estimate a country's Paris 2024 medal total
[Country/NOC dropdown: 206 options, showing name + actual Total]
[Model dropdown: Random Forest | RF (log1p target)]
[Predict medal count]  →  result card:
   Estimated total: ~X medals   |   Official result: Y   |   Difference: ±Z
   Feature values used (read-only, 7 rows)
   Note: estimate ≠ forecast; association model on one Games edition.
```

- Reuse the existing dark/neutral Gradio styling; result as `gr.HTML` card
  like the classification result panel.
- Read-only feature echo so users see exactly what the model consumed —
  satisfies "never silently substitute inputs" (all 7 features are always
  computable from real data; `mean_age` may rest on few non-null ages —
  surface `n_age_missing`-style caveat in the note if relevant).
- Global filter bar does **not** apply (country-level model, independent
  population) — state this in the block's caption.

## 6. Technical limitations & risks

- **Zero-inflation/skew:** 114/206 NOCs have Total=0; estimates will be
  noisy for small delegations — must be stated, not hidden.
- **CV instability:** per-fold R² ranged widely (one Linear fold ≈ −2.8);
  the limitations markdown already says this — the interactive card should
  echo "estimate, not forecast".
- **Test-selected model:** log1p-RF's test win doesn't replicate in CV —
  present both variants, don't crown a winner interactively.
- **No causality:** feature importance = association (already documented).
- **Memory:** a 200-tree RF on 206×7 is ~1–2 MB — negligible vs the 512 MB
  budget; lazy-load like `models.py` does. **No new dependencies**
  (joblib/sklearn/pandas all present).
- **Compatibility:** independent of `MODEL_A_VARIANT` — the new artifact is
  a separate file; classification path untouched.
- **Global filters:** must remain unaffected (documented non-interaction).

## 7. Estimated implementation (for the authorized task)

| File | Change |
|---|---|
| `notebooks/11_country_regression_inference.ipynb` | **new** — retrain identical nb08 recipe, persist `models/country_regressor_plain.joblib` + `country_regressor_log1p.joblib` + metadata JSON (features, target, metrics, versions) |
| `app/regmodel.py` | **new** (~80 lines) — NOC feature computation (port of nb08 cell-6 aggregation), lazy model load/cache, `predict_noc(code, variant)` returning estimate + feature dict |
| `app/dashboard.py` | add UI block in regression tab + one callback (~60 lines) |
| `app/smoke_test.py` | add regression-inference checks |
| `reports/` | task report |

No changes needed to `app/models.py`, `app/experiments.py`, charts, or any
existing artifact. Est. ~200 lines total, beginner-friendly style.

## 8. Testing plan (when implemented)

- Smoke suite + new checks: predict for USA/FRA (medal-rich) and a zero-medal
  NOC; verify estimate vs `country_regression_predictions.csv` values for
  test-set NOCs where comparable; both variants load; cache isolation;
  missing-data NOC edge cases.
- Re-run `measure_stages.py` — expect < +5 MB RSS.
- Manual: all 5 tabs, filters unaffected, W&B monitoring untouched.

## 9. Verdict

**Safe to proceed — with two conditions:**

1. Implementation requires a new notebook (11) that persists the regressor
   artifacts — this is *re-running the identical documented recipe*, not
   changing methodology; the model-selection caveat must be documented.
2. Scope = NOC-selector inference only. Free-form input sliders are
   **not recommended** (counterfactual inputs, misleading-forecast risk).

Awaiting authorization before implementing.
