# Task 13.1 — Repository & Deployment Readiness Audit

Date: 2026-12-25. Scope: pre-publication audit before GitHub + Hugging Face Spaces.

## 1. Repository structure findings

Project code is well organised: `src/` (pipeline), `app/` (dashboard),
`models/` (artifacts), `notebooks/` (8 executed notebooks), `reports/`,
`data/{raw,processed,external}`. **However, the project folder also contains
large amounts of unrelated content** (see §3) and **is not yet a git
repository** (`git status` → "not a git repository").

Required-at-runtime files: `app.py`, `app/`, `data/processed/*.parquet` (4.6 MB),
`data/external/*` (120 KB), `models/*.joblib` + `model_metadata.json`,
`reports/*.json|csv|png` (ML tab artifacts), `requirements.txt`.

Notebook-reproduction files: `src/`, `data/raw/*.csv` (Kaggle download),
`notebooks/`, `requirements.txt`.

## 2. Security audit — CLEAN

Scanned all project files (excluding `.venv/` and unrelated `tools/`):

- **No `.env`, `kaggle.json`, private keys, or credential files** found.
- W&B authentication uses the official `wandb login` / `WANDB_API_KEY`
  env-var flow only — **no key is hardcoded** in `notebooks/06` or anywhere
  else. Notebook outputs contain the W&B username/entity name (not a secret).
- `notebooks/wandb/` local run directories (1.4 MB, 235 files) contain run
  metadata/logs — no API keys inside `config.yaml`/`wandb-summary.json`
  (verified by key-name scan); they are gitignored via `wandb/` anyway.
- No secrets in reports or terminal-output captures.
- **Action taken:** none required. Recommendation: keep `.kaggle/`,
  `kaggle.json`, `.env*` ignored (already in `.gitignore`).

## 3. Git hygiene & large files

### `.gitignore` — FIXED (was a real delivery bug)

The old `.gitignore` had three problems:

1. **`*.json` blanket rule** would have excluded `models/model_metadata.json`
   and `reports/country_regression_{metrics,cv}.json` — all required at
   runtime by the ML tab. → Replaced with targeted credential patterns
   (`kaggle.json`, `.kaggle/`, `.env*`, `*.local.json`).
2. **`data/processed/` ignored** — but the dashboard cannot run without the
   parquet files, and an evaluator cloning the repo would have no way to
   produce them without the raw Kaggle data. → Un-ignored (4.6 MB, committed).
   `data/raw/` stays ignored (18 MB, re-downloadable).
3. **`models/*.joblib` ignored** — required at runtime. → Un-ignored with a
   comment recommending Git LFS for the 96 MB Random Forest.

### Unrelated files inside the project folder (must be moved out before `git init`)

| Item | Size | Status |
|---|---|---|
| `UnitySetup64-6000.1.13f1.exe` | **3.9 GB** | unrelated installer |
| `UnityHubSetup-x64.exe` / `.exe` | 193 MB | unrelated installer |
| `blender-4.5.18-windows-x64.zip` | 398 MB | unrelated archive |
| `tools/blender-4.5.18-windows-x64/` | extracted Blender tree | unrelated |
| `unity_*.json`, `unity_dl.html`, `process_wind.py` | small | unrelated scratch |
| `app_server.log` | 165 B | log (now ignored) |

These are now covered by `.gitignore` patterns **and** should physically be
moved out of the project folder — they are not part of the deliverable.

### File-size assessment (project files only)

| Path | Size | GitHub status |
|---|---|---|
| `models/random_forest_known_country.joblib` | **96 MB** | under the 100 MB hard limit but over the 50 MB warning — **Git LFS recommended** |
| `models/logistic_regression_unseen_country.joblib` | 5.5 KB | fine |
| `data/raw/` | 18 MB | ignored (Kaggle re-download) |
| `data/processed/` | 4.6 MB | commit |
| `data/external/` | 120 KB | commit |
| `notebooks/` | 3.8 MB | commit |
| `reports/` | 2.3 MB | commit |

## 4. Dependency audit — one fix applied

All 15 pinned requirements match the installed `.venv` exactly
(verified via `pip list --format=freeze`).

- **`joblib==1.6.0` added** — `app/models.py` imports it directly; it was only
  present transitively via scikit-learn.
- `gradio==6.34.0` + `plotly==7.2.0` — compatible with all figure builders
  (verified: dashboard builds and serves, smoke tests pass).
- `country_converter`/`lxml` are declared but only needed to *regenerate*
  `data/external/noc_*.csv` (the generator was a one-off); they are harmless
  to keep for reproducibility.
- Every direct import in `app/`, `app.py`, `src/` is covered by requirements.

## 5. Local execution audit — PASS

- `python app.py` launches (HTTP 200, 107 components served; all five tabs +
  three nested ML sections present in `/config`).
- **cwd-independence verified:** `build_dashboard()` succeeds when invoked
  with the project root inserted from a foreign working directory; all paths
  are `Path(__file__).resolve()`-relative (`app/data.py`, `app/models.py`,
  `app/experiments.py`, `src/config.py`).
- Both classification models load; clustering + regression artifacts load
  (lazy, once per process, with graceful missing-file states).
- `python -m app.smoke_test` → **all tests pass** (incl. Task 12.3 checks).
- **Fix applied:** `app.py` now reads `GRADIO_SERVER_NAME`/`PORT` env vars
  (defaults unchanged: 127.0.0.1:7860) — required for Spaces, harmless locally.

## 6. README — rewritten

Now covers: overview, objectives, dataset source/attribution, layout, setup,
data-file requirements (processed data committed; raw = Kaggle re-download),
pipeline runner, dashboard tabs & ML sections, experiment summary table with
honest headline metrics, W&B link, stack, deployment-pending notice, and repo
notes (96 MB model → LFS; no secrets).

## 7. Hugging Face Spaces compatibility — READY with notes

| Requirement | Status |
|---|---|
| Entry point `app.py` | ✅ works; now honours `PORT`/`GRADIO_SERVER_NAME` |
| `requirements.txt` | ✅ complete & pinned |
| Runtime data | ✅ `data/processed` + `data/external` committed (4.7 MB) |
| Model artifacts | ⚠️ RF joblib 96 MB — commit via **Git LFS** (Spaces supports LFS) or the Space will fail to load Model A |
| Experiment artifacts | ✅ `reports/*.json|csv|png` now trackable (gitignore fixed) |
| Raw data / Kaggle | ✅ not needed at runtime |
| W&B key | ✅ not needed at runtime |
| Memory | ✅ ~16 GB Space ample (pandas + 96 MB joblib ≈ <1 GB RSS) |
| Repo hygiene | ⚠️ move unrelated installers/tools out before pushing |

**Recommended Space config:** Gradio SDK, Python 3.11+, `requirements.txt`
installed by the template, `app.py` as entrypoint, CPU basic is sufficient,
`GRADIO_SERVER_NAME=0.0.0.0` + `PORT=7860` injected by the platform.

## 8. Remaining blockers

1. `git init` + first commit not yet done (intentionally — awaiting review).
2. Move unrelated Unity/Blender/scratch files out of the folder.
3. Decide Git LFS for `random_forest_known_country.joblib` (96 MB).
4. Push to GitHub, then create the Space.

## 9. Recommended next steps

1. Review this audit; relocate unrelated files.
2. `git init && git add . && git commit` (verify `git status` shows no
   `.venv`, raw data, wandb logs, or unrelated binaries staged).
3. Optionally `git lfs track "models/*.joblib"` before committing.
4. Push to GitHub; create HF Space (Gradio SDK) from the repo.
5. Smoke-test the deployed Space.
