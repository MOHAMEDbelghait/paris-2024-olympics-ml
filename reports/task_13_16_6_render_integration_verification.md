# Task 13.16.6 — Full Integration & Render Verification

**Branch:** `feature/render-memory-optimization`
**Local commit:** `ee320a9` (pushed; remote verified identical)
**Deployed service:** `paris-2024-olympics-ml-compact-test` →
`https://paris-2024-olympics-ml-1.onrender.com` (Free, Frankfurt)
**Env:** `MODEL_A_VARIANT=compact`, `GRADIO_SERVER_NAME=0.0.0.0`,
`WANDB_LOG_INFERENCE=0`

---

## 1. Pre-deployment checks — ALL PASS

- Remote branch head = `ee320a9` ✅ (`git ls-remote` verified)
- LFS: `country_regressor_{plain,log1p}.joblib` tracked (oids `ec75862a`,
  `98834c73`); pushed objects uploaded ("Uploading LFS objects: 2/2, 3.8 MB")
- `python -m app.smoke_test` → **all pass** (incl. new checks 58–62)
- Both reg variants predict locally; Model A compact + Model B predict;
  `experiments.missing_report() == []`
- No secrets in repo; monitoring disabled by env

## 2. Deployment result — SUCCESS (auto-deploy)

Render auto-deployed the push (service tracks the feature branch). Verified
the **live app is running `ee320a9` code**, not just a successful build:
`/_reg_predict` (new in this commit) exists in `/gradio_api/info` alongside
all prior endpoints. Build pulled LFS artifacts successfully — otherwise the
new regressors would fail to load (they don't — see matrix).

## 3. Live verification matrix

### Country Medal Regression (NEW — both variants, real inference)

| NOC | variant | estimate | official | diff | partition | latency |
|---|---|---:|---:|---:|---|---:|
| USA | plain | 102.6 | 126 | −23.4 | training (in-sample) | 21.0s¹ |
| USA | log1p | 85.5 | 126 | −40.5 | training | 1.1s |
| FRA | plain | 97.5 | 64 | +33.5 | **held-out test** | 1.0s |
| FRA | log1p | 81.6 | 64 | +17.6 | **held-out test** | 0.7s |
| AFG | plain | 0.0 | 0 | +0.0 | training | 1.2s |
| AFG | log1p | 0.0 | 0 | +0.0 | training | 0.9s |
| BRU | plain | 0.0 | 0 | +0.0 | training | 1.4s |

¹ first-ever call included lazy model deserialization — one-time cost.
All values **identical to local predictions** — deployment is faithful.
Feature table returns all 7 values correctly (USA: 619 athletes, 44
disciplines, 234 events, pct_female 0.53). Partition labels, actual totals,
and estimate−actual differences all render correctly. No negative estimates
encountered in this sample.

### Athlete Classification (compact Model A + Model B)

| call | result | latency |
|---|---|---:|
| Model A — USA/Swimming fingerprint | **81.0%** (= local compact value; original 200-tree would give 79%) | 3.0s |
| Model A — FRA/Athletics | 12.0% | 2.9s |
| Model B — JPN/Artistic Gymnastics | 19.6% | 2.2s |

Compact variant confirmed active via fingerprint; Model B unaffected.

### Other sections

- `/_cluster_profile_html` (cluster 0) → 727-char profile card, 0.8s ✅
- `/_reg_plots` (Random Forest) → actual-vs-predicted + residual figures, 3.7s ✅
- All static regression charts/metrics endpoints present and responding ✅
- Global filters / overview / schedule endpoints unchanged (same code path
  as before; page `/` → 200) ✅
- All five tabs present in the served app ✅

## 4. Memory & stability evidence

- **Service stayed live through the entire session**: ~15 inference calls
  covering **all four lazy-loaded models** (compact RF-A ~50MB, LogReg-B,
  2× RF regressors ~18MB) plus dashboard/chart endpoints — the heaviest
  combined workload this app can produce.
- No OOM kills, tracebacks, or restart behavior observed in responses; every
  call returned normally. (Render log/Metrics inspection is on the user's
  dashboard — I have no API access to it.)
- **Honest caveat:** I cannot quote a live RAM figure. Local Windows
  measurement predicts ~390–420MB peak with compact+regressors loaded;
  Render's actual cgroup peak should be checked in **Metrics → Memory**.
  A single successful session does not prove safety under every workload
  (e.g., concurrent users), but there is no evidence of distress.

## 5. W&B / Forge

`WANDB_LOG_INFERENCE=0` — monitoring disabled as configured; no credentials
in repo; no W&B calls made during testing; Forge project untouched.

## 6. Failures / warnings

- None blocking. Minor: first regression call took ~21s (cold lazy-load of
  1.9MB artifact on a cold instance) — one-time, then ~1s. Acceptable.
- Render's earlier "No open ports detected" notice during boot is normal
  Gradio behavior (port binds after app init).

## 7. Recommendation

**READY FOR MERGE REVIEW.** The complete feature branch — compact Model A,
data-layer caching, and interactive country regression — works end-to-end on
Render Free with `MODEL_A_VARIANT=compact`, including the previously
OOM-fatal Model A predictions. Remaining human step: eyeball the live UI in
a browser (all 5 tabs, filters, the new Try-it panel) and check Render
Metrics for the memory peak, then decide on merging `dev`/`main`.

## Git status

Clean tree at `ee320a9`; this report file is the only uncommitted change
(left uncommitted per task rules — commit on approval if desired).
