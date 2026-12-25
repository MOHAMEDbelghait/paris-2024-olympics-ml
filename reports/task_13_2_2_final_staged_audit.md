# Task 13.2.2 — Final Staged Files Audit (read-only)

Date: 2026-12-25. **No files were staged, unstaged, modified, committed, or pushed during this audit.**

## 1. Repository state

- Branch: **`main`** — `git branch --show-current` → `main`
- Remotes: **none** (`git remote -v` empty)
- Commits: **0** ("branch 'main' does not have any commits yet")
- Staged entries: **`git status --short` = 104 lines, all `A`** — zero unstaged/untracked surprises beyond expected
- `git ls-files` = **104** — matches the expected count exactly (103 project files + `task_13_2_git_preparation.md` from 13.2 + `task_13_2_1_complete_folder_cleanup.md` from 13.2.1)
- `git diff --cached --stat`: 104 files, 21,232 insertions

## 2. Complete staged manifest (104 files)

```
.gitattributes
.gitignore
README.md
app.py
app/__init__.py
app/charts.py
app/dashboard.py
app/data.py
app/experiments.py
app/models.py
app/smoke_test.py
data/external/_geocode_raw.json
data/external/continent_reference.html
data/external/country_reference.html
data/external/noc_continent.csv
data/external/noc_iso3.csv
data/external/noc_reference.html
data/external/venue_coordinates.csv
data/processed/athletes.parquet
data/processed/coaches.parquet
data/processed/events.parquet
data/processed/medallists.parquet
data/processed/medals.parquet
data/processed/medals_total.parquet
data/processed/ml_dataset.parquet
data/processed/nocs.parquet
data/processed/results.parquet
data/processed/schedules.parquet
data/processed/schedules_preliminary.parquet
data/processed/teams.parquet
data/processed/venues.parquet
models/logistic_regression_unseen_country.joblib   (LFS pointer)
models/model_metadata.json
models/random_forest_known_country.joblib         (LFS pointer)
notebooks/01_data_exploration.ipynb
notebooks/02_ml_data_preparation.ipynb
notebooks/03_model_training.ipynb
notebooks/04_model_explainability.ipynb
notebooks/05_final_models.ipynb
notebooks/06_wandb_experiments.ipynb
notebooks/07_athlete_clustering.ipynb
notebooks/08_country_medal_regression.ipynb
reports/athlete_cluster_assignments.csv
reports/athlete_cluster_metrics.json
reports/athlete_cluster_profiles.csv
reports/athlete_clustering_report.md
reports/country_medal_regression_report.md
reports/country_regression_coefficients.csv
reports/country_regression_cv.json
reports/country_regression_feature_importance.csv
reports/country_regression_metrics.json
reports/country_regression_predictions.csv
reports/dashboard_data_dictionary.md
reports/data_processing_report.md
reports/data_validation.md
reports/eda_summary.md
reports/figures/fig_cluster_k_selection.png
reports/figures/fig_cluster_pca.png
reports/figures/fig_cluster_silhouette_compare.png
reports/figures/fig_cluster_sizes.png
reports/figures/fig_confusion_matrices.png
reports/figures/fig_country_corr.png
reports/figures/fig_country_eda.png
reports/figures/fig_country_importance.png
reports/figures/fig_country_model_compare.png
reports/figures/fig_country_pred_resid.png
reports/figures/fig_country_top15.png
reports/figures/fig_feature_importance.png
reports/figures/fig_final_confusion.png
reports/figures/fig_groupkfold.png
reports/figures/fig_model_comparison.png
reports/figures/fig_overfitting.png
reports/figures/fig_roc_pr.png
reports/figures/fig_threshold.png
reports/figures/fig_wandb_ModelA_RF_known_country_cm.png
reports/figures/fig_wandb_ModelA_RF_known_country_curves.png
reports/figures/fig_wandb_ModelB_LogReg_unseen_country_cm.png
reports/figures/fig_wandb_ModelB_LogReg_unseen_country_curves.png
reports/figures/fig_wandb_rf_importance.png
reports/final_model_report.md
reports/ml_data_dictionary.md
reports/ml_preparation_summary.md
reports/model_comparison.md
reports/model_explainability.md
reports/model_results_groupkfold.csv
reports/model_results_optionB.csv
reports/model_results_test.csv
reports/task_11_1_dashboard_foundation.md
reports/task_11_2_global_continental.md
reports/task_11_3_athlete_profiles.md
reports/task_11_4_competition_arena.md
reports/task_11_5_machine_learning.md
reports/task_12_3_ml_dashboard_integration.md
reports/task_13_1_repository_readiness_audit.md
reports/task_13_2_1_complete_folder_cleanup.md
reports/task_13_2_git_preparation.md
reports/wandb_experiment_report.md
reports/wandb_final_audit.md
requirements.txt
src/__init__.py
src/config.py
src/data_loader.py
src/preprocessing.py
src/run_pipeline.py
```

*Note: this audit report itself (`task_13_2_2_final_staged_audit.md`) is
created after staging and is therefore intentionally untracked — it can be
staged with the first commit if desired.*

## 3. Required-contents verification — ALL PRESENT

| Requirement | Status |
|---|---|
| README + requirements.txt | ✅ |
| `app.py` + all 7 app modules | ✅ |
| All 8 notebooks | ✅ |
| Both model artifacts + `model_metadata.json` | ✅ |
| All 13 processed parquets | ✅ |
| External geo files (continent/ISO3/venue coords + source HTML) | ✅ |
| Experiment artifacts (cluster + regression JSON/CSV) | ✅ |
| All reports + 22 figures | ✅ |

## 4. Exclusion verification — CLEAN

Pattern scan of `git ls-files` for `.venv`, `data/raw`, `.env`, `kaggle`,
`Unity*`, `blender`, `tools/`, `process_wind`, `app_server`, `wandb/run-*`,
`__pycache__`, `.ipynb_checkpoints`: **0 matches**. The external archive
(`../seds-project_archive`) is outside the repository. No required
JSON/CSV/PNG/model file is ignored — verified by presence in the manifest.

## 5. Git LFS verification — PASS

`.gitattributes`: `models/*.joblib filter=lfs diff=lfs merge=lfs -text` ✅

Staged blob contents (`git cat-file -p :<path>`) are **LFS pointers**, not
binaries:

- `models/random_forest_known_country.joblib` → pointer, `size 96239596`
  (**96,239,596 B ≈ 91.8 MiB**), sha256 `170476e0…`
- `models/logistic_regression_unseen_country.joblib` → pointer, `size 5531`
  (**5.5 KB**), sha256 `10bdca58…`

`git lfs ls-files` lists both with `*` (fully LFS-tracked). No large binary
exists as an ordinary Git object.

## 6. Staged security check — CLEAN

Scanned every staged text file (all non-binary/non-HTML staged content,
**including full notebook JSON with outputs**) for credential patterns:
API-key assignments, `PRIVATE KEY` blocks, password/secret assignments —
**zero detections**. (W&B notebook outputs contain only the username/entity
name, which is not a credential.) No secret values were displayed.

## 7. Verdict

The staged index is exactly the intended 104-file project deliverable:
clean, LFS-correct, secret-free, with all runtime-required artifacts present
and all unrelated content excluded. **Ready for the first commit pending
user approval.**
