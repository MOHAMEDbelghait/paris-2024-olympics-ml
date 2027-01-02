# Task 13.16.3 — Isolated Render Deployment Test Runbook (Compact Model A)

**Branch:** `feature/render-memory-optimization` · **Commit:** `6b4170c` (+ doc commit)
**Status:** PREPARED — service NOT yet created. Human executes §5, then reports back.

---

## 1. What this test is (and is not)

An **isolated, temporary** Render Web Service on the Free plan, built from
`feature/render-memory-optimization` with `MODEL_A_VARIANT=compact`, to learn
whether the full dashboard + compact Model A fits in 512 MB. It does **not**
touch the production service (`paris-2024-olympics-ml`, branch `main`,
`render.yaml` Blueprint) in any way.

## 2. Current deployment configuration (inspected)

`render.yaml` (production Blueprint — **do not modify for this test**):

- service `paris-2024-olympics-ml`, runtime python, plan free,
  region frankfurt, **branch `main`**
- build `pip install -r requirements.txt` · start `python app.py`
- env: `GRADIO_SERVER_NAME=0.0.0.0`, `WANDB_LOG_INFERENCE=0`

`requirements.txt` pins `scikit-learn==1.10.0`, `joblib==1.6.0`,
`gradio==6.34.0` — matches the environment the compact artifact was trained
under (sklearn 1.10.0; verified: system-python kernel at 1.9.1 **cannot**
unpickle it, .venv/Render at 1.10.0 can).

`.python-version` = `3.13.16` → Render auto-detects Python 3.13.

`app.py` honors `PORT` (Render injects it) and `GRADIO_SERVER_NAME`.
`app/models.py` selects Model A's artifact via `MODEL_A_VARIANT`
(`compact`/`100`/`rf100` → 100-tree file; unset/anything else → original
200-tree). Original artifact remains in the repo as rollback.

**Conclusion:** no manifest change needed. The temporary service is created
entirely in the Render dashboard (§5) — zero committed config changes, zero
risk to production.

## 3. Git LFS verification — PASSED

- `.gitattributes`: `models/*.joblib filter=lfs` — covers the new artifact.
- `git lfs ls-files`: all three models tracked
  (`logistic_regression…` 10bdca58, `random_forest_known_country` 170476e0,
  `random_forest_known_country_100_trees` **b43424a7**).
- Committed blobs are proper LFS pointers (oid + size 48,156,876 verified via
  `git cat-file`); the 48 MB object uploaded to GitHub LFS on push
  ("Uploading LFS objects: 100% (1/1), 48 MB").
- Working-tree file is a real sklearn pickle (magic bytes verified), not a
  pointer.
- **Render supports Git LFS** and fetches LFS objects during build.
  Caveats: LFS egress bandwidth is metered on GitHub (1 GB/month free) — one
  deploy ≈ 145 MB total model payload, well within quota; if the service
  rebuilds often, watch the quota. If a deploy ever produced a pointer-text
  `.joblib`, the fix is `git lfs pull` locally isn't relevant — Render-side it
  would mean LFS fetch failure; check build logs for "LFS" lines.

## 4. Pre-deployment validation — PASSED

Environment: project `.venv`, Python 3.13.16, sklearn 1.10.0, joblib 1.6.0,
gradio 6.34.0 (the `seds-venv` kernelspec — **not** system Python 3.13/1.9.1).

- `MODEL_A_VARIANT=compact python -m app.smoke_test` → **all pass**
- Default (unset) smoke test → **all pass** (original still default)
- Variant switching: both artifacts coexist in cache under distinct keys;
  predictions differ correctly; switching back returns exact original
  probabilities; invalid value falls back to original
- Model B predict unchanged; importance charts work for both variants
  (261 features); unknown categories handled (`handle_unknown="ignore"`);
  missing-input validation intact
- Live launch test with Render-equivalent env
  (`PORT=7891 GRADIO_SERVER_NAME=0.0.0.0 MODEL_A_VARIANT=compact python app.py`):
  bound successfully, `GET /` → 200, `/gradio_api/info` → valid API spec
- No secrets in repo; W&B monitoring stays off (`WANDB_LOG_INFERENCE` unset/0)

## 5. Human runbook — create the temporary service

1. Render dashboard → **New → Web Service** (do **not** use the Blueprint —
   that would touch `render.yaml`/production).
2. Connect repo `MOHAMEDbelghait/paris-2024-olympics-ml`.
3. Settings:

   | Setting | Value |
   |---|---|
   | Name | `paris-2024-olympics-ml-compact-test` |
   | Branch | `feature/render-memory-optimization` |
   | Runtime | Python (auto from `.python-version` → 3.13) |
   | Region | Frankfurt (same as prod) |
   | Instance | **Free** |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `python app.py` |
   | Health Check Path | `/` |

4. Environment variables:

   | Key | Value |
   |---|---|
   | `GRADIO_SERVER_NAME` | `0.0.0.0` |
   | `MODEL_A_VARIANT` | `compact` |
   | `WANDB_LOG_INFERENCE` | `0` |

   No `WANDB_API_KEY` for this test — monitoring stays off (Forge untouched).
5. Deploy. First build downloads ~145 MB of LFS models — expect a few extra
   minutes; check build logs for LFS fetch lines.
6. When live, open `https://<service>.onrender.com` (cold start ~45–60 s on
   free tier).

### Verifying the compact model is actually active

There is no UI label for the artifact (intentional — no user-facing config).
Verify indirectly:

- **Env var check:** Render dashboard → service → Environment shows
  `MODEL_A_VARIANT=compact`.
- **Prediction fingerprint:** in the ML tab, Model A, enter
  Age 19 · Height 168 · Female · USA · Swimming · Athlete · 2 events →
  locally the compact model gives **p≈0.81** vs original **p≈0.79**
  (validated in Task 13.16.2 tests). A value near 0.81 confirms compact;
  0.79 means the env var didn't apply.
- **Memory graph:** Metrics tab → Memory. Expect ~370–420 MB resident peak
  if compact loaded (vs ~512+ crash territory for the 200-tree).

### What to exercise (acceptance checklist)

- [ ] Service builds & starts; `/` returns 200 after cold start
- [ ] All 5 tabs render: Overview/KPIs, Global & Continental, Athlete
      Profiles (search + profile), Competition Arena & Schedule, Machine Learning
- [ ] Model A predict works **without OOM/restart** (the key test)
- [ ] Model B predict works
- [ ] Clustering section + country medal regression render
- [ ] Model A importance chart renders (this is what eagerly loads Model A)
- [ ] Repeated predicts (5–10×) — no memory creep, no restarts
- [ ] Leave idle 15 min → revisit; document spin-down/restart behavior
- [ ] Render Metrics: peak memory < ~480 MB sustained; note the max
- [ ] Logs: no traceback/OOM-kill entries during the session

### Rollback / cleanup

- Rollback within the test: change `MODEL_A_VARIANT` to `original` (or
  delete the var) → manual deploy → original 200-tree loads again.
- When done: **Settings → Delete** the service. Nothing else to revert —
  production service, `main`, `dev`, and `render.yaml` were never touched.

## 6. Acceptance criteria

PASS requires **all** of: builds+starts · compact Model A predicts without
OOM across repeated use · all tabs/features functional · memory peak
comfortably under 512 MB with headroom · no crash-loop restarts · cold-start
and idle behavior documented · W&B path unchanged (still off by default).
A single page load is **not** sufficient.

## 7. Known limitations / risks

- Windows RSS (374 MB post-Model-A) ≠ Render cgroup peak; Linux/Python
  allocator behavior differs — the test exists precisely to measure this.
- Render free-tier RAM is shared/burstable; neighbors can cause noisy-neighbor
  OOM even when the app fits — document any such events honestly.
- LFS fetch is a build-time dependency; a GitHub LFS outage would fail the
  build (retry usually suffices).
- Gradio cold start + 145 MB model deserialization may make first paint slow
  (~45–90 s) — expected on free tier, not a defect.
- If compact still OOMs: next lever is `rf_50` (17 MB artifact, −0.009
  PR-AUC, already evaluated in notebook 09) or deferring the eager
  importance-chart model load.

## 8. Files changed this task

- `reports/task_13_16_3_render_deployment_test_runbook.md` (this file) — only.
- No code/config changes were needed; everything required already exists on
  the branch.
