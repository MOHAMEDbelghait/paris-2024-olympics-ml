# Task 13.2 — Repository Cleanup, Git Init & Staging Report

Date: 2026-12-25. No commit created; no remote; nothing pushed.

## 1. Files & folders relocated → `C:\Users\Mohamed\OneDrive\Desktop\seds-project_archive\`

| Item | Original path | Destination | Size |
|---|---|---|---|
| UnitySetup64-6000.1.13f1.exe | project root | `seds-project_archive/` | 3.7 GB |
| UnityHubSetup-x64.exe | project root | `seds-project_archive/` | 185 MB |
| UnityHubSetup.exe | project root | `seds-project_archive/` | ~1 KB |
| blender-4.5.18-windows-x64.zip | project root | `seds-project_archive/` | 380 MB |
| tools/ (extracted Blender 4.5.18) | project root | `seds-project_archive/tools/` | 892 MB |
| unity_dl.html | project root | `seds-project_archive/` | 217 B |
| unity_mods.json | project root | `seds-project_archive/` | 188 B |
| unity_rel.json | project root | `seds-project_archive/` | 22 KB |
| unity_rel2.json | project root | `seds-project_archive/` | 188 B |

Total relocated ≈ **5.3 GB**. Nothing was deleted; archive is outside the repo.

## 2. Left in place (purpose uncertain / trivial)

- `process_wind.py` (3 KB) — name suggests an unrelated scratch script, but its
  purpose is uncertain; gitignored anyway. Left in place per the doubt rule.
- `app_server.log` (165 B) — stray log; gitignored. Left in place.

## 3. Final `.gitignore` (verified)

`.venv/`, `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.ipynb_checkpoints/`,
`wandb/` (local run dirs at any level), `data/raw/`, `kaggle.json`, `.kaggle/`,
`.env`, `.env.*`, `*.local.json`, `*.log`, `app_server.log`, OS/editor files,
plus the unrelated-file patterns (Unity*/blender/tools/process_wind) as a
safety net now that they've been moved.

**Included (not ignored):** `data/processed/` (13 parquets, required at
runtime), `data/external/` (7 reference files), `models/` (3 files), all
`reports/` JSON/CSV/PNG/MD, all notebooks, `src/`, `app/`. No blanket `*.json`
rule remains.

## 4. Git LFS — configured

- `git lfs version` → **git-lfs/3.7.1** ✅
- `git lfs install --local` done; `.gitattributes` tracks `models/*.joblib`
- `git lfs ls-files` confirms **both** joblibs are LFS pointers:
  `random_forest_known_country.joblib` (96 MB) and
  `logistic_regression_unseen_country.joblib` (5.5 KB) — the 96 MB binary is
  **not** a normal Git object.

## 5. Git initialization

- `git init -b main` → repository created on branch `main`.
- No remote configured. No commit made. Nothing pushed.

## 6. Staging summary

- **102 files staged** (`git add -A`), 21,062 insertions.
- Breakdown: app 7, src 5, notebooks 8, reports 54, data 20 (13 processed +
  7 external), models 3, root files (README/app.py/requirements/.gitignore/
  .gitattributes).
- `git status --short` shows only `A` entries — no modifications, no
  untracked leftovers of consequence.
- `.git/` ≈ 100 MB locally (LFS object store holds the 96 MB model — expected;
  remote push will send only the LFS pointer + LFS objects to LFS storage).

## 7. Large staged files

| File | Size | Storage |
|---|---|---|
| `models/random_forest_known_country.joblib` | 96.2 MB | **Git LFS** |
| `data/processed/athletes.parquet` | 3.2 MB | regular git |
| (all other files) | < 1 MB each | regular git |

Only one file exceeds 50 MB — the RF model, correctly in LFS.

## 8. Security & staging verification

- Staged-file scan for credential patterns (api_key/PRIVATE KEY/password
  assignments): **no hits**.
- `git ls-files` contains **no** `.venv`, `data/raw`, `.env`, `kaggle`,
  `wandb/run-*` dirs, `__pycache__`, `.ipynb_checkpoints`, installers,
  `tools/`, or scratch files. (The only "wandb" matches are legitimate
  project files: notebook 06, W&B report MDs, figures.)
- Required JSON metadata staged: `model_metadata.json`,
  `athlete_cluster_metrics.json`, `country_regression_{metrics,cv}.json`,
  `data/external/_geocode_raw.json`.
- Archive directory is a sibling of the repo — cannot be staged.

## 9. Post-cleanup tests

- `python -m app.smoke_test` → **all tests pass** (incl. Tasks 11.x–12.3).
- App still serving HTTP 200 on :7860 after relocation (unrelated files were
  never referenced by the app).
- Both classification models + clustering + regression artifacts verified
  loading via the smoke suite.

## 10. Remaining blockers

- **None technical.** Awaiting user review before the first commit.
- Optional follow-up: `git lfs env` sanity check on the machine that pushes;
  ensure Git LFS bandwidth quota on GitHub is acceptable (96 MB one-time).
