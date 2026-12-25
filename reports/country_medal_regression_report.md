# Country Medal Regression — Experiment Report (Task 12.2 / 12.2.1)

**Notebook:** `notebooks/08_country_medal_regression.ipynb`
**Question:** How well can delegation characteristics explain Paris 2024 country medal totals?
**Revision:** Task 12.2.1 corrected the country universe — all participating NOCs, including zero-medal delegations.

## 1. Corrected country universe

- **206 NOCs** = all distinct valid `athletes.country_code` values (verified NOC delegations).
- **92 positive-medal NOCs** — official `medals_total` standings rows, values preserved exactly (verified row-by-row: all 92 `Total` values identical after join).
- **114 zero-medal NOCs** — verified participants absent from standings, assigned `Total = 0`.
- **0** standings NOCs missing from the athlete universe; **0** duplicate `country_code`; **0** missing targets.
- **Σ Total = 1,043 before and after the join** — unchanged.
- Target distribution: min 0, median **0**, mean 5.06, max 126 (USA). The earlier 92-NOC version had median 5 — the correction roughly doubles zero-inflation.
- Documented source discrepancy unchanged: `medals.csv` has 1,044 award records vs 1,043 standings total (Indonesia women's singles badminton bronze, `medal_code = NaN`); the official standings remain the target.

## 2. Features (unchanged)

`n_athletes`, `n_female`, `n_male`, `pct_female`, `mean_age`, `n_disciplines`, `n_events` — all grouped by `country_code`, no medal-derived inputs, no country identity.

## 3. Models and validation

80/20 split (`random_state=42`): **164 train / 42 test**. 5-fold CV on train only via out-of-fold `cross_val_predict`; the log-target model's CV is back-transformed with `expm1` so **all CV numbers are on the original medal scale**.

### Test-set metrics (n=42)

| Model | MAE | RMSE | R² |
|---|---|---|---|
| Dummy (mean) | 8.49 | 16.68 | −0.06 |
| Linear Regression | 4.72 | 8.95 | 0.696 |
| Random Forest | 3.84 | 9.00 | 0.692 |
| RF (log1p target) | **3.22** | **7.65** | **0.778** |

### CV on training set — original medal scale

| Model | CV R² | CV MAE | CV RMSE |
|---|---|---|---|
| Dummy (mean) | −0.03 | 5.92 | 13.70 |
| Linear Regression | **+0.70** | 3.39 | 7.36 |
| Random Forest | **+0.71** | 2.36 | 7.29 |
| RF (log1p target) | +0.54 | 2.35 | 9.14 |

Per-fold R² (plain models) is **unstable**: Linear folds {+0.63, +0.78, −2.77, +0.22, +0.35}; RF {+0.75, +0.70, −0.46, +0.58, +0.55}. A fold containing unusual NOCs can destroy R².

## 4. Do models beat the baseline?

**Yes — genuinely this time.** Unlike the medal-winners-only version (where CV R² was ≈ 0 or negative), both Linear and RF achieve CV R² ≈ +0.70 on the corrected population, clearly above Dummy (−0.03). Caveat: the task became easier — predicting zero for small delegations captures most of the signal, so high R² partly reflects zero-inflation rather than fine-grained medal-count prediction (RF test MAE ≈ 3.8 medals on counts up to 126).

## 5. Feature associations

RF importance: `n_events` 0.26 > `n_female` 0.22 > `n_athletes` 0.19 > `n_male` 0.16 > `n_disciplines` 0.14; `pct_female`/`mean_age` negligible. LR coefficients (standardised): `n_female` +9.8, `n_athletes` +5.5, `n_events` +2.4 positive; `n_disciplines` −6.1 (collinearity with `n_events` — signs unstable, interpret cautiously). Delegation **size and program breadth** remain the dominant associations — but they proxy national resources, qualification systems, and host effects; **not causal**.

## 6. Outputs

- `country_regression_metrics.json` — test metrics (all models)
- `country_regression_cv.json` — original-scale CV results
- `country_regression_predictions.csv` — 168 test prediction rows (42 NOCs × 4 models)
- `country_regression_feature_importance.csv`, `country_regression_coefficients.csv`
- Figures: `fig_country_{eda,corr,top15,pred_resid,model_compare,importance}.png` (regenerated)

## 7. Limitations

n=206 but extreme zero-inflation; single edition (features and outcomes contemporaneous → explanatory, not forecasting); country-level aggregation; unstable per-fold R²; collinear features make individual coefficients unreliable; host-nation effect unmodelled. Performance is real but modest in practical terms (MAE ~2–4 medals).

## 8. Reproducibility

Executed clean-kernel via `jupyter-nbconvert --execute --inplace`: only pandas/numpy/matplotlib/seaborn/scikit-learn; `random_state=42` throughout; cwd anchored to project root.
