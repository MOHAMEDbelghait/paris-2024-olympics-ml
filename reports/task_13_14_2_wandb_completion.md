# Task 13.14.2 — W&B MLOps Deliverable Completion

Date: 2026-02-14 · Branch: `dev` · Endpoint: Forge/CoreWeave W&B

## Phase 1 — Verified resources

All known resources verified live via `wandb.Api()` (wandb 0.32.0) and
authenticated GraphQL against `https://api.forge.coreweave.com`.

| Resource | Status | Evidence |
|---|---|---|
| 6 baseline runs | ✅ | LogReg/DT/RF × A/B; PR-AUC 0.386–0.746; run IDs below |
| `olympics_ml_dataset:v0` | ✅ | type `dataset`, COMMITTED, alias `latest` |
| Sweep `8mi9nb7r` | ✅ | state RUNNING (sweep job), 10 finished trials + 3 crashed stragglers |
| `copper-sweep-8` | ✅ | best trial, val PR-AUC 0.6766 / ROC-AUC 0.8542, n_estimators=200, max_depth=None |
| Learning curves `0qi3w2kq` | ✅ | `learning_curves_v1`, train/val logloss+prauc for both models |
| Both final model artifacts | ✅ | `athlete-medal-rf-known-country:v0`, `athlete-medal-logreg-unseen-country:v0` (type `model`, COMMITTED) |
| Registry | ✅ (prior task 13.9) | `model-registry` collections with `production`+`latest` aliases |
| Inference runs | ✅ | 4× `live_inference_v1` (1 finished: `v19osj07`; 2 "running"; 1 crashed), `inference_logging_example` (5-row `inference_records` table), `final_model_evaluation_figures` |

Key run URLs (all under
`https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml`):

- Baselines: `0qy4b5to` (LogReg A), `wsri9h9j` (DT A), `n9ykfcvw` (RF A),
  `ap1y7pzz` (LogReg B), `wigy62p9` (DT B), `ejhcf3hv` (RF B)
- Sweep best: `dv3cpqyv`; test eval: `kk4r5dwx`
- Learning curves: `0qi3w2kq`; figures: `dfyda86u`; telemetry: `v19osj07`

## Phase 2 — Public access

- Project GraphQL: `public: null`, `isPublished: false`, `access: "PRIVATE"`.
- Anonymous GraphQL `project(...)` → `null` (confirmed private).
- Entity `belghaitmohamed1-ooooooooooozyy`: `privateOnly` was `true`; set to
  `false` via `updateEntity` (only change applied — no other entity fields
  touched). Anonymous project query still returns `null` afterwards.
- **No API mutation exists to set per-project public visibility** on this
  Forge schema (315 mutations inspected; `public`/`access` are read-only
  fields; `CreateProjectInput.access` applies at creation only).
- **Result: project remains private.** Manual step required (below).
- Mitigation delivered: the W&B **Report share link** was enabled via the
  official SDK (`Report.enable_share_link()`), giving a tokenized
  reviewer-facing URL. Anonymous API verification of share-link content was
  not possible from CLI (share tokens resolve through the frontend flow);
  a browser incognito check is recommended.

### Manual step for the user
Forge UI → project `paris-2024-olympics-ml` → **Settings → Project
visibility → Public** (or Share → make project public). After that the
project URL above opens without login.

## Phase 3 — Dashboard organization

- `project.views` is empty (`{}`): the workspace has no saved custom
  sections; all 37 runs appear in the default runs table.
- Programmatic workspace-section creation was **not** attempted: the
  workspaces API requires an existing saved view spec, and hand-authoring
  panel specs risks corrupting the default view.
- The created **Report** (Phase 4) serves as the organized evidence view,
  grouped exactly along the four requested sections (experiments, sweeps,
  dataset/models, monitoring).
- Recommended manual organization (5 min in UI): workspace sections —
  *Experiment Tracking* (6 baselines + `RF_sweep_best_test_eval`),
  *Sweeps* (10 trials of `8mi9nb7r`), *Artifacts & Registry* (pinned
  artifact/registry panels), *Monitoring* (`live_inference_v1`,
  `inference_logging_example`).

## Phase 4 — W&B Report

**Created successfully** via `wandb-workspaces` v2 API (`upsertView`,
type `runs`).

- Title: `Paris 2024 Olympics — MLOps Lifecycle & Monitoring`
- URL: <https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml/reports/Paris-2024-Olympics-%E2%80%94-MLOps-Lifecycle-&-Monitoring--VmlldzoxODQ5NjI1Nw==>
- Share link (tokenized, reviewer-facing): same URL +
  `?accessToken=zlqbkscgbrblscpamyjawqlgblomwgokwf3ueqiyxkbb1aq6tw47suaxs6eiycdr`
- Contents: 7 sections matching the requested lifecycle structure, 4 panel
  grids (baseline metrics bar chart, sweep val-PR-AUC bar chart,
  monitoring telemetry bar chart) plus real metric tables and direct run
  links. All numbers taken from live run summaries — no synthetic data.
- A probe view created during spec-format discovery was deleted
  (`deleteView`); only the final report remains.
- Generator script kept at `make_report.py` (re-runnable, idempotent-ish:
  re-running creates a new view — delete old first if regenerating).

## Phase 5 — Challenge 2 gap audit

| Practical requirement | Status |
|---|---|
| Different ML algorithm + HPO | ⚠️ Partial — Logistic Regression exists as Model B baseline/final, but the only recorded sweep (`8mi9nb7r`) is **Random Forest**. A separate LogReg sweep is **missing** — recommended next task, not launched here. |
| Monitoring | ⚠️ Partial — inference **telemetry** (probability, latency, feedback) is implemented and logged. This is **not** labeled-outcome monitoring: no ground-truth labels arrive post-prediction, so drift/performance-decay detection is not measurable. Formal drift detection = future work. |
| Automated retraining | ⚠️ Partial — Paris 2024 is a completed event; no real new outcomes arrive. An **offline, clearly-labeled retraining demonstration** (simulate new labeled data → retrain → register new artifact version → compare) should be added in a separate Jupyter notebook. Not implemented here per constraints. |

## Phase 6 — Repository documentation

- `README.md` W&B section updated with the project URL, report URL, and an
  honest note that the project is private with the report share link as the
  reviewer entry point + manual public-visibility instructions.
- This report created. `make_report.py` added (report generator).
- No secrets committed; the share `accessToken` is a view-share token (not
  an API credential) and is included only in this internal report, not README.

## Manual actions still required

1. Set project visibility to **Public** in the Forge UI (no API path exists).
2. Open the report share link in an incognito browser to confirm anonymous
   rendering; if the token flow fails, use step 1 instead.
3. (Optional) Organize workspace sections per Phase 3 recommendations.
4. Future tasks: LogReg sweep, labeled-outcome monitoring design,
   offline retraining demo notebook.

## Testing

- `python -m app.smoke_test` — all pass (no app code changed).
- `git diff --check` — clean.
- LFS pointers untouched; no model artifacts, notebooks, or deployment
  files modified. `main` untouched; all work on `dev`.
