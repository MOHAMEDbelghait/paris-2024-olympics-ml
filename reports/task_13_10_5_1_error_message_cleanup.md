# Task 13.10.5.1 — Internal Paths Removed from Error Messages

Date: 2027-01-01. Branch: `dev`.

## Affected call sites

Six `_exp_error(...)` call sites in `app/dashboard.py` passed raw exception
text (`{e}` f-strings or `str(e)`), which could embed filesystem paths in
user-facing messages:

| Line (pre-fix) | Section | Before | After |
|---|---|---|---|
| ~466 | `_cluster_overview_md` | `f"Clustering overview ({e})"` | `"Clustering overview"` |
| ~492 | `_cluster_profile_html` | `_exp_error("profile", str(e))` | static HTML: "Athlete profile information is temporarily unavailable. Please try again later." |
| ~513 | `_cluster_static_figures` | `_exp_error("figures", str(e))` | `"Cluster charts"` |
| ~543 | `_reg_overview_md` | `f"Regression overview ({e})"` | `"Regression overview"` |
| ~578 | `_reg_cv_markdown` | `_exp_error("markdown", str(e))` | `"Cross-validation details"` |
| ~599 | `_reg_static_figures` | `_exp_error("figures", str(e))` | `"Regression charts"` |

Also normalized six now-unused `except Exception as e:` bindings to
`except Exception:` (behavior identical).

The remaining `_exp_error("image", "PCA figure")` call site already used a
static label — unchanged. No other UI strings carry exception details.

## What did NOT change

- Exception handling structure, fallback return types, and graceful-degradation
  behavior — identical.
- Model inference, filters, callbacks, monitoring, W&B logic — untouched.
- Model artifacts / LFS pointers — untouched (`git lfs ls-files` still 2).
- The hardcoded "329 distinct events" note — explicitly out of scope.

## Tests executed

- `python -m app.smoke_test` → **All smoke tests passed**.
- Failure-path verification (monkeypatched missing artifacts):
  - `_cluster_overview_md()` → "> **Clustering overview is temporarily
    unavailable.** Please try again later."
  - `_cluster_profile_html(0)` with broken profiles file → static safe HTML.
  - `_cluster_static_figures()` → safe figure notice + "Cluster charts is
    temporarily unavailable."
  - Leak check: no `nonexistent`, `C:`, `Errno`, `.json`, `.csv` strings in
    any rendered error output.
- `git diff --check` → clean (only LF/CRLF informational warnings).

## Git

- Commit: see below (pushed to `origin/dev`, normal push).
- Includes `app/dashboard.py`, this report, and
  `reports/task_13_10_5_merge_readiness_audit.md` (untracked audit report
  from Task 13.10.5).
