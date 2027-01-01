# Task 13.16.7 — Text Contrast Audit & Fix

**Branch:** `feature/render-memory-optimization` @ `ee320a9` (+ CSS fix)
**Status:** fixed + smoke-tested; uncommitted pending review.

---

## 1. Components audited

All five tabs and nested sections:

- **Overview & KPIs** — KPI cards (`.kpi*`), medal donut/bar/table charts
- **Global & Continental** — world map, treemap, continent bars, geo notes
- **Athlete Profiles** — search box, profile card (`.ath-*`), badges,
  missing-data markers
- **Competition Arena & Schedule** — date/status/venue dropdowns, Gantt,
  map, session table
- **Machine Learning** — classification inputs/result card/importance chart,
  clustering controls/profile, regression Try-it panel (NOC + variant
  dropdowns, result card, feature table) + all static charts/tables

Also audited: all dynamically generated HTML (`_profile_html`,
`_ml_predict_core`, `_reg_predict`, `_cluster_profile_html`, KPI cards,
`_exp_error` markdown), Plotly figure text (empty states `#666`, Gantt
`#374151`, axis/legend defaults), and `gr.themes.Soft()` component
treatments (dropdowns, inputs, dataframes, buttons, checkboxes).

## 2. Finding: the theme is light, not dark

`app.py` launches `gr.themes.Soft()` — a **light** theme. There are **no
dark surfaces** in the dashboard, so the risk profile is inverted from the
task's premise: everything sits on white/light backgrounds and needs dark
text. Gradio's own components (inputs, dropdown menus, tables, buttons,
checkboxes, date pickers) ship with correct dark-on-light contrast — no
changes needed there, and none were made.

## 3. Contrast problems found & fixed

All problems were in the custom CSS block (`dashboard.py`, `css = """..."""`)
used by `.kpi*` and `.ath-*` classes — the only hand-styled surfaces.

| selector | was | on | ratio | verdict | now |
|---|---|---|---:|---|---|
| `.kpi-sub` (11px tertiary) | `#9ca3af` | `#fff` | ~2.6:1 | **FAIL** | `#6b7280` (~4.8:1 ✅ AA) |
| `.ath-photo-note` (11px italic) | `#9ca3af` | `#fff` | ~2.6:1 | **FAIL** | `#6b7280` |
| `.ath-missing` (missing-data values, italics) | `#9ca3af` | `#fff` | ~2.6:1 | **FAIL** | `#6b7280` |
| `.ath-table td:first-child` (row labels) | `#6b7280` | `#fff` | ~4.8:1 | marginal pass | `#4b5563` (~7.5:1, more comfortable) |
| `.kpi` / `.ath-card` border | `#e5e7eb` | — | decorative | very faint | `#d1d5db` (clearer edge) |
| `.ath-table` row separators | `#f3f4f6` | — | decorative | near-invisible | `#e5e7eb` |

Already-passing, unchanged: `.kpi-label`/`.ath-sub`/`.ath-empty` `#6b7280`
(4.8:1 AA), `.kpi-value`/`.ath-name` `#111827`, badge `#374151`/`#e5e7eb`
(~7:1), medalist badge `#92400e`/`#fef3c7` (~5.9:1), avatar white-on-`#4C78A8`
(~4:1, bold 20px = large text, AA large ✅), Plotly `#666` empty-state text
(5.7:1).

## 4. Changes made — one file

`app/dashboard.py` — CSS block only (6 declarations). **Zero behavioral,
layout, model, or data changes.** No new dependencies, no per-component
hacks — the fix is shared classes, exactly the "prefer shared CSS" approach.

## 5. Verification

- `python -m app.smoke_test` → **all pass** (incl. regression checks 58–62)
- App launched locally (PORT=7893): `/` → 200, dashboard builds with new CSS
- Live preview opened for manual eyeball (browser preview was offered; the
  human can click through tabs/dropdown-open states — component internals
  are theme-managed and were already compliant)
- Contrast ratios computed against WCAG relative-luminance formula; every
  text-on-light pairing now ≥4.5:1 (AA) for small text

## 6. Remaining issues / honest notes

- **Placeholder text** inside Gradio inputs is theme-controlled (Soft theme
  uses a mid-gray that passes); no overrides were needed.
- Disabled/loading states are theme-managed; unchanged.
- `.ath-sub` at `#6b7280`/4.8:1 passes AA but is the minimum-margin element;
  if the professor wants extra punch it could go to `#4b5563` — left as-is
  to preserve the visual hierarchy (subordinate notes should look subordinate).
- No dark surfaces exist, so the "don't force black on dark" constraint was
  trivially satisfied — nothing dark was touched.

## Files changed

- `app/dashboard.py` (CSS block only)
- `reports/task_13_16_7_text_contrast_audit.md` (this file)

Git: clean except the uncommitted 13.16.6 report + this report; awaiting
review before commit.
