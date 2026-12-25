# Task 13.2.1 — Complete Project Folder Cleanup

Date: 2026-12-25. Archive destination: `C:\Users\Mohamed\OneDrive\Desktop\seds-project_archive\` (outside the repo). Nothing deleted; nothing committed or pushed.

## 1. Items moved in this pass

| Item | Original path | Destination | Why unrelated |
|---|---|---|---|
| `process_wind.py` | project root | `seds-project_archive/process_wind.py` | Audio-ffmpeg script for a game ambience track ("Stormhill Shack wind"); reads/writes `C:\Users\Mohamed\Downloads`, uses `imageio_ffmpeg` — zero references to this project |
| `app_server.log` | project root | `seds-project_archive/app_server.log` | Stray Gradio launch log (165 B) |
| `notebooks/wandb/` | `notebooks/wandb/` (235 files, 1.4 MB) | `seds-project_archive/notebooks/wandb/` | Local W&B run sync directories — regenerable artifacts; runs already synced to the W&B server (artifact links visible in notebook 06 outputs); gitignored anyway |
| `notebooks/belghaitmohamed1-ooooooooooozyy/` | `notebooks/` | `seds-project_archive/notebooks/belghaitmohamed1-ooooooooooozyy/` | Empty directory auto-created by the W&B SDK (entity name); no files inside |

Previously relocated (Task 13.2, for completeness): Unity installers ×3,
Blender zip, `tools/` (extracted Blender), `unity_*.json/html` scratch files —
all now in the same archive root.

## 2. Uncertain items investigated

- **`data/raw/paris-2024-olympic-summer-games.zip`** — kept: it is the
  original Kaggle download archive; `data/raw/` is intentionally preserved
  for pipeline reproduction (gitignored, but part of the project's data).
- **`__pycache__/` dirs** (`app/`, `src/`) — kept: regenerable Python caches,
  gitignored, harmless.
- **`data/external/*.html`** reference pages — kept: source documents for the
  hand-built NOC→continent/ISO3 mappings.
- **`reports/figures/*.png`, `reports/*.json|csv`** — kept: required runtime
  inputs for the ML dashboard tab.

## 3. Final project directory structure

```
seds-project/
├── .git/                  # repository (branch main, 103 staged files)
├── .gitignore / .gitattributes
├── .venv/                 # project virtual environment
├── README.md / requirements.txt / app.py
├── app/                   # dashboard package (data, charts, models, experiments, smoke_test)
├── src/                   # data pipeline (config, loaders, preprocessing, runner)
├── notebooks/             # 01–08 executed notebooks only
├── models/                # 2 joblib pipelines + model_metadata.json
├── reports/               # all reports, metrics, figures
└── data/
    ├── raw/               # Kaggle CSVs + results/ (gitignored, preserved)
    ├── processed/         # 13 parquet tables (committed, runtime-required)
    └── external/          # NOC/venue reference CSVs + source HTML
```

## 4. Preservation & git verification

- All required paths intact: `.git/`, `.venv/`, `data/{raw,processed,external}`,
  `app/`, `src/`, `notebooks/` (8 notebooks), `models/` (3 files), `reports/`,
  `requirements.txt`, `README.md`, `app.py`.
- `git status --short` → **103 staged files, all `A`, zero unexpected
  entries**; `git ls-files` = 103. Staged index unchanged by the cleanup
  (moved items were untracked/gitignored — none were staged).
- Archive confirmed outside the repository (`..\seds-project_archive`).

## 5. Test results

- `python -m app.smoke_test` → **all tests pass**.
- Dashboard still serving HTTP 200 on http://127.0.0.1:7860 (launched before
  cleanup; all moved items were unreferenced).
- Classification models, clustering artifacts, regression artifacts all load
  via the smoke suite.

## 6. Remaining unrelated items

**None.** Every non-obvious remaining item is project-required (see §2).
The project folder now contains exclusively Olympics-ML project content.
