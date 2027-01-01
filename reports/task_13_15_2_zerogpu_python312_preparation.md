# Task 13.15.2 — Hugging Face ZeroGPU Deployment Preparation (Python 3.12.12)

Date: 2026-02-14 · Branch: `dev` @ `490f600` → new commit · Mode: preparation only (no Space created, nothing uploaded)

## Phase 1 — Isolated Python 3.12.12 environment

- System Python 3.12 was **3.12.6** — not the target. Installed exact
  **CPython 3.12.12** via `uv` (managed runtime, nothing system-wide touched).
- Existing `.venv` (3.13.16) untouched. `.python-version` unchanged (3.13.16).
- Isolated venv: `%TEMP%\seds-hf312-venv` → `Python 3.12.12` ✅

## Phase 3 — Dependency validation (Python 3.12.12)

`pip install -r requirements.txt` — **all 16 pins resolved with zero version
changes or conflicts.** Verified imports:

- gradio 6.34.0, pandas 3.1.2, numpy 2.5.5, pyarrow 27.0.0, plotly 7.2.0,
  scikit-learn 1.10.0, joblib 1.6.0, wandb 0.32.0, country_converter 1.4,
  lxml 6.2.1 — all import cleanly.
- Linux wheels: every pinned package ships manylinux wheels; no
  Windows-only dependencies. ✅
- `requirements.txt` **unchanged** — same pins work on both 3.12 and 3.13.

`python -m app.smoke_test` on 3.12.12 → **All smoke tests passed.**

## Phase 5 — Application validation (Python 3.12.12)

| Check | Result |
|---|---|
| `build_dashboard()` initializes | ✅ Blocks built, no errors |
| All 5 tabs preserved | ✅ Overview & KPIs · Global & Continental · Athlete Profiles · Competition Arena & Schedule · Machine Learning |
| All 3 ML sections | ✅ Athlete Classification · Athlete Clustering · Country Medal Regression |
 | Model A predict | ✅ p=0.605, predicted=1, threshold 0.4 (2.5 s incl. joblib load) |
| Model B predict | ✅ p=0.104, predicted=0, threshold 0.5 |
| Clustering artifacts | ✅ metrics + profiles load |
| Regression artifacts | ✅ metrics/cv/predictions/importance/coefficients load |
| Data/report paths | ✅ all resolve from repo root |
| `PORT` honored | ✅ served on PORT=7899 |
| `GRADIO_SERVER_NAME=0.0.0.0` | ✅ bound 0.0.0.0, HTTP 200 (test server killed after) |
| W&B logging | disabled during test (unset) ✅ |

## Phase 2 — README frontmatter

Prepended HF Spaces YAML to `README.md` (body untouched):

```yaml
---
title: Paris 2024 Olympics ML Dashboard
emoji: 🏅
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: "6.34.0"
python_version: "3.12.12"
app_file: app.py
---
```

No `suggested_hardware` — ZeroGPU is chosen in Space settings, per spec.

## Phase 4 — CPU-only architecture preserved

No PyTorch/CUDA/TF added, no `@spaces.GPU`, no `spaces` imports, no model/
threshold/feature changes. Pure sklearn CPU inference unchanged.

## Phase 6 — W&B Forge configuration (for Space settings, not yet applied)

| Setting | Type | Value |
|---|---|---|
| `WANDB_API_KEY` | **Secret** | existing Forge key (endpoint embedded in key — no `WANDB_BASE_URL` needed) |
| `GRADIO_SERVER_NAME` | Variable | `0.0.0.0` |
| `WANDB_LOG_INFERENCE` | leave **unset** | monitoring disabled by default |
| `WANDB_ENTITY` | optional | `belghaitmohamed1-ooooooooooozyy` |

Dashboard renders with zero credentials; monitoring degrades gracefully.

## Phase 7 — LFS verification

`git lfs ls-files`: both `models/*.joblib` tracked via LFS
(`random_forest_known_country` 96 MB, `logistic_regression_unseen_country`
5.5 KB). On-disk files are real binaries (verified joblib content, not
pointer text). HF Hub supports Git LFS — Space clone should fetch real
files; **verify on first build** (fallback: upload `.joblib` directly to the
Space repo). `.gitattributes` intact; models unchanged.

## Phase 8 — Memory notes / ZeroGPU uncertainty

- Render Free OOM'd on Model A at 512 MB; Windows peak ~417 MB.
- **Do NOT assume CPU Basic's 16 GB applies to ZeroGPU** — ZeroGPU memory is
  dynamic/different; actual RSS must be measured after deploy.
- Lazy model loading + caching unchanged; RF loads on first Model A request.

## Remaining manual steps (user)

1. Create HF Space (Gradio SDK), select **ZeroGPU** hardware in settings.
2. Push `dev` content to the Space repo (git push; LFS transfers automatically).
3. Add `WANDB_API_KEY` secret + `GRADIO_SERVER_NAME=0.0.0.0` variable.
4. Run the 11-point remote acceptance checklist (audit report
   `task_13_15_1_huggingface_readiness_audit.md` §9).
5. Measure real memory/inference latency on ZeroGPU before enabling
   `WANDB_LOG_INFERENCE`.

## Known uncertainties

- ZeroGPU Python 3.12.12 is within supported range (3.10/3.12) but exact
  patch-level runtime on HF is platform-controlled.
- ZeroGPU quota/queue behavior for an all-CPU app is untested — Space may
  idle-sleep normally; GPU quota only meters `@spaces.GPU` calls (none).
- Git LFS fetch inside Space build unverified until first deploy.
