# Task 13.15.1 — Hugging Face Spaces Deployment Readiness Audit

Date: 2026-02-14 · Branch: `dev` · Mode: READ-ONLY (no files modified)

## Current Git state

- Branch `dev` @ `490f600`, synced with `origin/dev`. One untracked file:
  `reports/task_13_14_3_wandb_public_visibility.md` (preserved).
- `main` @ `fed027b` untouched. `render.yaml` unchanged.

## 1. Entry point — READY, no code change strictly required

`app.py` is already Spaces-aware:

- `server_port` ← `PORT` env (HF injects it) ✅
- `server_name` ← `GRADIO_SERVER_NAME` env, default `127.0.0.1` ⚠️ — on Spaces
  the variable must be set to `0.0.0.0` (Space Variable, no code change) or the
  default changed later.
- `share` ← `GRADIO_SHARE` env (leave unset) ✅
- No Windows-only paths (`pathlib`, relative to repo root) ✅
- All five tabs + three ML sections initialize inside `build_dashboard()` ✅
- No mandatory local services; everything reads committed files ✅

**Verdict: `app.py` works as the HF `app_file` as-is.**

## 2. Dependencies — compatible, with notes

`requirements.txt` (all exact pins):
pandas 3.1.2, numpy 2.5.5, pyarrow 27.0.0, matplotlib 3.11.2, seaborn 0.13.2,
plotly 7.2.0, ipykernel/jupyter stack, scikit-learn 1.10.0, joblib 1.6.0,
wandb 0.32.0, **gradio 6.34.0**, lxml 6.2.1, country_converter 1.4.

- `.python-version` = `3.13.16`; all pins are pure-Python or ship manylinux
  wheels → Linux CPU install expected to work on Python 3.13.
- **No GPU/CUDA/torch deps** — sklearn CPU only. ✅
- HF guidance: do **not** pin `gradio` in requirements on Spaces — the
  platform locks it via `sdk_version:` in README frontmatter. Keeping the pin
  is harmless but redundant; can be removed at deploy time.
- Jupyter stack (ipykernel/nbconvert/nbformat/jupyter_client) is only needed
  for notebooks — could be dropped from a Space requirements file to slim the
  build, but harmless to keep.

## 3. Hugging Face configuration — README frontmatter REQUIRED

Current `README.md` has **no YAML frontmatter**. For a git-pushed Gradio
Space, the repo-root `README.md` must carry HF metadata, e.g.:

```yaml
---
title: Paris 2024 Olympics ML Dashboard
sdk: gradio
sdk_version: 6.34.0
app_file: app.py
python_version: "3.13"
suggested_hardware: cpu-basic
---
```

This must be **added without removing existing project documentation** —
frontmatter is prepended, body stays. (Not done in this task.)

## 4. Runtime files — all tracked, ~105 MB total

| Needed at runtime | Files | Size |
|---|---|---|
| `data/processed/` | athletes, medallists, medals, medals_total, events, nocs, schedules, venues, **ml_dataset** parquets (9 of 13; results/teams/coaches/schedules_preliminary unused) | ~5.3 MB |
| `data/external/` | noc_continent.csv, noc_iso3.csv, venue_coordinates.csv | <0.1 MB |
| `reports/` | athlete_cluster_{profiles.csv,metrics.json}, country_regression_{metrics.json,cv.json,predictions.csv,feature_importance.csv,coefficients.csv}, figures: 4× fig_cluster_*.png + 5× fig_country_*.png | ~3 MB |
| `models/` | random_forest_known_country.joblib (**96 MB, Git LFS**), logistic_regression_unseen_country.joblib (5.5 KB), model_metadata.json | ~96 MB |
| Code | app.py, app/*.py, requirements.txt | <0.5 MB |

- `data/raw/` is gitignored — correctly excluded. ✅
- All paths resolve from repo root via `Path(__file__).parent.parent`. ✅
- **Git LFS on HF:** HF Hub supports LFS; Space builds git-clone with LFS.
  Must be verified on first deploy — fallback is uploading the two `.joblib`
  files directly into the Space repo via the HF UI/API.
- Estimated clone/build size: **~105 MB** (well under 50 GB disk). ✅

## 5. Memory — comfortable on CPU Basic (16 GB)

- Render Free (512 MB) OOM'd on Model A; local peak RSS ~417 MB.
- HF CPU Basic = **16 GB RAM, 2 vCPU, 50 GB disk** → ~38× headroom. Model A
  inference that killed Render will fit easily.
- Data loading is lazy + cached (`_cache` dicts); parquet total ~5 MB.
- Models lazy-load per process; RF pipeline ~96 MB on disk → maybe ~300–400
  MB RSS when loaded — fine.
- Concurrency: Gradio queue default handles sequential-ish requests; 16 GB
  tolerates a few simultaneous Model A inferences.

## 6. W&B / Forge integration — secrets only, no code change

`app/monitoring.py` already implements everything needed:

- Off by default (`WANDB_LOG_INFERENCE` unset → disabled). ✅
- Dashboard renders fully without any credentials. ✅
- Forge endpoint is **embedded in the API key itself** — verified locally:
  `wandb.Api()` resolves `base_url = https://api.forge.coreweave.com`
  automatically from `WANDB_API_KEY`. No `WANDB_BASE_URL` needed. ✅
- Reads `WANDB_ENTITY`, `WANDB_PROJECT` (default already correct),
  `WANDB_LOG_INFERENCE`.

**Recommended HF Space secrets** (Settings → Variables and secrets → Secrets):

| Name | Value | Why secret |
|---|---|---|
| `WANDB_API_KEY` | existing Forge key | credential — never commit |
| `WANDB_LOG_INFERENCE` | `1` (only if monitoring wanted) | could be a plain Variable instead |
| `WANDB_ENTITY` | `belghaitmohamed1-ooooooooooozyy` | optional (key default works) |
| `GRADIO_SERVER_NAME` | `0.0.0.0` | Variable (not secret) — required for binding |

Monitoring failures degrade gracefully (`_ensure_run` never raises). ✅

## 7. Hosting options (current official HF docs)

### Option A — Standard Gradio Space, CPU Basic

- Hardware: 2 vCPU / **16 GB RAM** / 50 GB disk — **$0/hour**.
- **Catch:** creating a Gradio/Docker Space on `cpu-basic` requires a **paid
  plan — PRO $9/month for personal accounts** (Team/Enterprise for orgs).
  Free accounts get HTTP 402 on creation. Static Spaces are the only free
  non-ZeroGPU option.
- Python 3.13 supported on standard Gradio SDK. ✅
- Deployment: push repo to the Space's git remote (or HF "Duplicate from
  GitHub"), build runs `pip install -r requirements.txt` + `python app.py`.

### Option B — Free ZeroGPU Space

- Free for **personal accounts in good standing** (verified email, account
  >30 days): **up to 2 ZeroGPU Spaces**. No payment needed.
- Hardware: dynamic NVIDIA RTX Pro 6000 — irrelevant here; app is CPU-only.
- Gradio SDK only ✅, but **Python limited to 3.10/3.12** — our 3.13.16 is
  **incompatible**; would require `python_version: "3.12"` + re-verification
  of the dep set (all support 3.12, but it's an untested config).
- ZeroGPU is designed for GPU-decorated functions (`@spaces.GPU`); an
  all-CPU app gains nothing from it and may hit queue/quota friction.
  Daily GPU quota (5 min/day free) only meters GPU calls — CPU work shouldn't
  consume it, but the Space still schedules on ZeroGPU hardware.

**Recommendation: Option A if the user has/provisions PRO ($9/mo) — cleanest,
zero code risk. Option B is the only truly free route but requires a Python
3.12 downgrade test first.**

## 8. Deployment strategy

Safest path that never touches production `main`:

1. Create the HF Space (Gradio SDK) as a **new repo** — do not connect it to
   the GitHub repo's production branch.
2. Push the **`dev` branch content** to the Space repo (Space repos accept
   normal git push to `main`; LFS objects transfer via `git lfs push`).
3. Add the README frontmatter + Space Variables on the Space side only.
4. After validation, future updates = merge `dev`→`main` on GitHub as usual,
   then sync the Space repo (re-push or HF "duplicate/redeploy"). The Space
   never needs to track `main` automatically.

## 9. Remote acceptance checklist (post-deploy)

1. Space builds without error; `/` returns 200 within ~60 s cold start.
2. Overview & KPIs tab renders.
3. Global & Continental tab renders.
4. Athlete Profiles: search "BILES" returns results.
5. Competition Arena & Schedule renders sessions.
6. **Model A (RF) prediction returns a probability** — the Render OOM case;
   must succeed on 16 GB.
7. Model B (LogReg) prediction works.
8. Clustering section renders profiles/PCA/silhouette.
9. Country Medal Regression renders metrics/charts.
10. With `WANDB_LOG_INFERENCE=1` + secret set: a prediction creates a
    `live_inference_v1` event on Forge (verify in W&B UI).
11. Anonymous (incognito) browser session works end-to-end.

## Required changes before deployment (minor)

1. Add HF YAML frontmatter to `README.md` (prepend only).
2. Set Space Variable `GRADIO_SERVER_NAME=0.0.0.0` (or accept a 1-line
   `app.py` default change on `dev`).
3. Choose plan: PRO for CPU Basic, or test Python 3.12 for free ZeroGPU.
4. Verify Git LFS model fetch on first Space build.

## Manual actions needed from user

- HF account: confirm plan eligibility (PRO vs free+30-day ZeroGPU).
- Create the Space, add `WANDB_API_KEY` secret (+ optional variables).
- Decide whether monitoring stays off by default on the public Space
  (recommended: leave `WANDB_LOG_INFERENCE` unset initially).

## Final verdict: **READY WITH MINOR PREPARATION**

App code needs no changes; blockers are account/plan-level (PRO for
cpu-basic, or py3.12 retest for ZeroGPU) plus README frontmatter and Space
variables — all small, well-defined steps.
