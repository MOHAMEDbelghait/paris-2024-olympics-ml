# Task 13.11 (Render) — Free Hosting Pre-Deployment Preparation

Date: 2027-01-01. **No deployment was created.** This is a readiness audit.

## 1. Render Free-tier constraints (verified against current docs)

Source: https://render.com/docs/free, /web-services, /python-version,
/blueprint-spec (fetched 2027-01-01).

- Compute: **0.1 CPU / 512 MB RAM** (`free` plan).
- Spins down after **15 min** without inbound traffic; wakes in **~1 minute**
  (loading page shown meanwhile).
- **750 free instance-hours/month** per workspace; ephemeral filesystem;
  no persistent disks on Free; possible restarts anytime.
- Python: default for new services is now **3.14.10**; any released version
  ≥3.7.3 selectable via `.python-version` or `PYTHON_VERSION`.
- Must bind **`0.0.0.0`** and respect injected **`PORT`** (default 10000).

## 2. Measured memory usage (Windows, psutil — already installed)

Script measured RSS stage-by-stage (`measure_mem.py`, since deleted):

| Stage | RSS |
|---|---|
| Interpreter | 18 MB |
| + numpy/pandas/sklearn/joblib/plotly | 113 MB |
| + gradio import | 172 MB |
| + `build_dashboard()` | **253 MB** |
| + all parquet tables loaded | 270 MB |
| + Model A (96 MB joblib) load + predict | **416 MB** |
| + Model B load + predict | 416 MB |
| + 20 extra predictions | 417 MB |
| + clustering/regression artifacts | 414 MB |

**Peak ≈ 417 MB** — and this *excludes* the live HTTP server (uvicorn/Gradio
queue run in-process and add overhead). Realistic deployed peak is likely
**~440–480 MB vs the 512 MB limit** — only ~6–14% headroom.

**Verdict: BORDERLINE, not comfortably safe.** It may fit, but any spike
(large filter result, concurrent requests, Gradio queue) risks OOM-kill on
the 0.1-CPU/512MB instance. Recommend deploying once to observe Render's
memory metrics before the presentation; do **not** rely on it as the sole
demo channel. No model simplification was done (per constraints).

## 3. Git LFS retrieval

- `.gitattributes` tracks `models/*.joblib` via LFS; `git show HEAD:…` confirms
  the repo stores **pointer files**; working tree has real content
  (`sklearn.pipeline` magic bytes verified).
- Render's deploy does a standard `git clone` **with LFS smudge** — Render
  community threads confirm LFS objects are downloaded during deploy
  (failures surface as "Error downloading object" when the *GitHub* LFS
  quota is hit, not a Render limitation). **No `git lfs pull` step needed.**
- Caveat: GitHub free LFS quota ≈ **1 GB/month bandwidth**; each deploy pulls
  ~92 MB — fine for occasional deploys, avoid rapid redeploy loops.
- Fallback if LFS ever fails: release assets / external storage — not needed now.

## 4. Python & dependency compatibility

- Local: **Python 3.13.16**; Render default would be 3.14.10 → **pinned**
  `.python-version` = `3.13.16` so Render uses the tested minor line
  (sklearn 1.10 / pandas 3.1.2 / numpy 2.5.5 all have cp313 wheels; nothing
  Windows-only in requirements.txt).
- `requirements.txt` is complete for runtime; it also pulls notebook-only
  packages (ipykernel, nbconvert…) — harmless, just slower builds.
  `wandb` is imported lazily inside `monitoring.py` only when enabled.
- Gradio 6.34.0, Plotly 7.2.0, joblib 1.6.0 — pure-Python/wheel installs, OK.

## 5. Port/host configuration — no code change needed

`app.py` already reads `PORT` (default 7860) and `GRADIO_SERVER_NAME`
(default 127.0.0.1). Render sets both via `render.yaml` env vars
(`GRADIO_SERVER_NAME=0.0.0.0`; `PORT` injected by Render). Health check
path `/` returns the Gradio shell with HTTP 200.

## 6. W&B on Render

- `WANDB_LOG_INFERENCE=0` set in `render.yaml`; monitoring stays opt-in.
- `app/monitoring.py` degrades gracefully without credentials — verified in
  smoke tests (checks 51–55). No keys in repo; the previously used local
  W&B login is untouched and unused on Render.

## 7. Filesystem / runtime artifacts

All paths are `Path(__file__).resolve().parent.parent`-relative — OS-agnostic.
Required at runtime (all git-tracked, verified via `git ls-files`):

- `data/processed/*.parquet` (12 tables, ~4.6 MB)
- `data/external/{noc_continent,noc_iso3,venue_coordinates}.csv`
- `models/{random_forest_known_country,logistic_regression_unseen_country}.joblib` + `model_metadata.json`
- `reports/*.csv|*.json` experiment outputs + `reports/figures/*.png` (9 static figs)

No runtime writes required (ephemeral FS safe). `.gradio/` (local tunnel
cert) added to `.gitignore`.

## 8. Files created/modified

- **Created:** `render.yaml`, `.python-version`
- **Modified:** `.gitignore` (+`.gradio/`)
- Temporary `measure_mem.py` created, used, deleted.
- **No app code, models, data, or notebooks changed.**

## 9. Tests

- `python -m app.smoke_test` → **all pass** (post-change).
- LFS pointer vs real-content check: done (above).
- Memory measurement: done (above).
- A full clean-venv rebuild was not run (would duplicate the existing
  py3.13.16 env); dependency compatibility is inferred from the identical
  local interpreter + pinned versions.

## 10. GitHub sync status — deployment would ship STALE code

Latest pushed commit is `1c7b7fa`. Uncommitted work that **must** be pushed
before deploying (Render builds from GitHub, not the local tree):

- `app/monitoring.py`, `app/dashboard.py`, `app/charts.py`, `app/smoke_test.py`
- `render.yaml`, `.python-version`, `.gitignore`
- `notebooks/01`, `notebooks/06` (docs only)
- All new `reports/*` (incl. figures used at runtime: `fig_learning_curves.png`
  is NOT needed at runtime; the 9 cluster/regression PNGs already tracked)

## 11. Remaining blockers / risks

1. **512 MB is tight** (~417 MB measured + server overhead). Risk of OOM on
   the free plan; mitigation = deploy once and watch metrics, or use the
   Cloudflare quick tunnel for the actual presentation.
2. **Sleep/wake**: 15-min idle spin-down + ~1-min cold start — rehearse the
   wake-up before presenting; the first hit after idle shows a loading page.
3. **0.1 CPU**: dashboard interactions will feel slower than local.
4. **Git LFS bandwidth**: ~92 MB per deploy against GitHub's 1 GB/month quota.
5. Uncommitted changes must be committed+pushed first (user action).

## 12. Recommendation

Render Free is **technically plausible but not guaranteed** — memory headroom
is thin and the service sleeps. Recommended strategy: keep the Cloudflare
tunnel as the primary presentation channel; optionally deploy to Render Free
as a backup/public permalink after pushing the pending commits, and verify
memory metrics on first boot.
