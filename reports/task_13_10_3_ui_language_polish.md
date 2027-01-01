# Task 13.10.3 — User-Facing Dashboard Language Polish

Date: 2027-01-01. Branch: `dev`. Wording-only changes; no functionality,
data, models, filters, or monitoring logic touched.

## Files modified

- `app/dashboard.py` — all user-visible text
- `app/charts.py` — chart titles / empty-state messages
- `app/monitoring.py` — disabled-state status line

## Main text changes

### Internal references removed
| Before | After |
|---|---|
| `athlete-level (medallists.csv)` KPI sub-label | `athlete-level medal records` |
| `Counts are award-level (medals.parquet), not athlete-level` | `award-level records — one per medal awarded, not per athlete` |
| `membership (Task 6 definition)` | `membership in a medal-winning team` |
| `see events.parquet for the 329 distinct events` | `329 distinct events at Paris 2024` |
| `Target definition: an athlete appearing in medallists.csv … (Task 6, Option A)` | `An athlete is considered a medalist when recorded as a medal recipient at Paris 2024, including members of medal-winning teams.` |
| `Verified evaluation metrics (from models/model_metadata.json)` | `Verified evaluation metrics` |
| `registry membership is unverified — see reports/wandb_final_audit.md` | `both models are registered in its Model Registry` (now accurate post-13.9) |
| `expected report artifact missing (see reports/). Re-run the corresponding notebook…` | `<what> is temporarily unavailable. Please try again later.` |
| `ML tabs are added in later development stages.` (outdated) | `Interactive exploration of athletes, medals, venues and machine-learning analyses from the Paris 2024 Games.` |

### Section rewrites (per spec)
- **Competition Arena**: now reads "Showing confirmed Paris 2024 competition
  sessions. Preliminary schedules are excluded from this view. The Sport
  filter applies to the schedule. Country and Medal filters are not
  applicable because competition sessions are not attributed to individual
  countries or medal outcomes." Venue attribution names OSM/ODbL +
  Wikipedia/Wikidata CC BY-SA directly — no doc-file reference.
- **Clustering**: title `Athlete Profile Clustering` + description
  "Explore three athlete groups identified through demographic and physical
  characteristics." "Saved experiment — Notebook 07" and notebook path
  removed; "completed notebook results" → "precomputed analysis results".
- **Regression**: title `Country Medal Regression` + description "Explore
  how national delegation characteristics are associated with medal totals
  across participating Olympic delegations." "Saved experiment —
  Notebook 08" removed; "in the notebook" → "during cross-validation".
- **Classification intro**: natural target definition (medal recipient at
  Paris 2024 incl. team members).
- Chart labels: treemap label now `Continent → Country → Sport → Medal`;
  "saved PCA projection"/"saved clusters"/"saved results"/"saved test
  predictions"/"Saved cluster profiles" → neutral wording; "No saved
  predictions" → "No test predictions available".
- Monitoring disabled text no longer exposes the env-var name.

### Preserved
- All data-source attribution (OSM, Wikidata, W&B link, IOC context).
- All methodology, metrics, thresholds, limitations, and caveats.
- Comments/docstrings referencing notebooks remain (not user-visible).

## Tests

- `python -m app.smoke_test` → **all pass** (incl. monitoring checks 51–55).
- `build_dashboard()` → OK; cluster/regression overview markdown renders
  the new titles; `_exp_error` returns the professional message.
- Post-change scan of `app/dashboard.py`: zero internal paths in
  user-visible strings (remaining hits are code comments only).

## Notes

- `git status`: only `app/{dashboard,charts,monitoring}.py` modified on
  `dev`; the two untracked reports preserved untouched.
- No commit/push per instructions.
