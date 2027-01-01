# Presentation Demo Runbook — Paris 2024 Olympics ML Dashboard

Target: ~8–10 minute live demo + defense. Everything below matches the
actual UI in `app/dashboard.py` — no invented controls.

Repo: https://github.com/MOHAMEDbelghait/paris-2024-olympics-ml
Launch (local): `.\.venv\Scripts\python.exe app.py` → http://127.0.0.1:7860

---

## 1. Pre-flight (do this the day before)

```powershell
cd C:\Users\Mohamed\OneDrive\Desktop\seds-project
.\.venv\Scripts\python.exe -m app.smoke_test   # expect: All smoke tests passed.
.\.venv\Scripts\python.exe app.py               # expect: Running on http://127.0.0.1:7860
```

Open http://127.0.0.1:7860 in your browser and click through **all five
tabs once** before presentation day — this also warms the artifact cache.
Take screenshots of each tab as backup (see §6).

---

## 2. Timed demo script (~9 min demo portion)

### 0:00–0:45 — Title + what this is
> "This is an end-to-end ML project on the Paris 2024 Olympics dataset —
> about 11,000 athletes. I built a data pipeline, trained three classical
> ML models, tracked experiments in Weights & Biases, and packaged it all
> into this interactive dashboard. Let me show you the app, then the ML."

### 0:45–2:00 — Tab 1: Overview & KPIs
**Do:**
1. Point at the 5 KPI cards (athletes, NOCs, sports, medal records, events).
2. Point at the medal donut (Gold/Silver/Bronze) and top-10 standings bar
   (USA 126, CHN 91, FRA 64…).
3. **Live filter demo:** in "Country / NOC" select **France** → KPIs,
   donut, and standings all update. Then click **Clear filters**.

**Say:**
> "Everything is filterable by country, sport, and medal type. The donut
> counts award-level records — 1,044 — while the standings chart uses the
> official NOC table — 1,043. That one-medal difference is a real data
> quirk I documented, not a bug I hid."

**Professor should get:** the app is real, data-backed, and honest about
its sources. **Don't** explain join keys or parquet files yet.

### 2:00–3:15 — Tab 2: Global & Continental
**Do:**
1. Show the **world choropleth** (medal awards by country).
2. Show the **treemap** — click/hover through Continent → Country → Sport.
3. Show the **continent × medal-type bars**.
4. Mention the note about `AIN`/`EOR` (Refugee/Neutral teams) appearing in
   bars but not the map.

**Say:**
> "I added geography that wasn't in the raw data — NOC-to-continent comes
> from the official Olympic Data Feed, and map polygons use ISO-3 codes via
> country_converter. Venue coordinates come from OpenStreetMap, which is
> why you'll see the OSM attribution on the map tab."

**Professor should get:** geo enrichment was a real engineering task, not
just `px.choropleth` on a column that existed.

### 3:15–4:30 — Tab 3: Athlete Profiles
**Do:**
1. In "Search by name" type **`biles`** → click **Search**.
2. Select **BILES Simone** from the "Matching athletes" dropdown → profile
   card appears.
3. Point out: name, country (USA), discipline (Artistic Gymnastics), age
   (27.4 at the Games), height shows "Not available" (~54% missing — real
   limitation), coach text, medalist badge.
4. Scroll to age violin/box + gender charts — mention the filtered
   population follows the global filters.

**Say:**
> "Search is case-insensitive partial matching over 11,113 athletes, capped
> at 50 results. Notice height says 'not available' — I never impute for
> display; the ML pipeline handles missingness internally with a flag."

**Professor should get:** profiles are honest about missing data; athlete
identity uses a unique code, not names (10 duplicate names exist).
**Don't** claim anything about Biles' performance — just show the card.

### 4:30–5:45 — Tab 4: Competition Arena & Schedule
**Do:**
1. Show the **sessions-per-day timeline** (stacked by FINISHED/CANCELLED/
   SCHEDULED).
2. Show the **Gantt chart** (venue × time).
3. Show the **venue map** — hover a marker to show sessions/sports/window.
   Point out the "approximate" note on temporary venues (La Concorde,
   Eiffel Tower Stadium).
4. Narrow the **From/To** dates to e.g. 2024-08-01 → 2024-08-05 to show
   filtering, then reset.
5. Note the on-screen text: country/medal filters don't apply here
   (sessions have no nation).

**Say:**
> "3,887 confirmed sessions across 35 venues. Schedule venue names only
> matched the venue catalog ~48% in the raw data, so I built an explicit
> 40-to-35 alias mapping — zero unmatched. Ten venues are flagged
> 'approximate' because they're temporary sites inside esplanades."

**Professor should get:** another messy-data problem solved explicitly.
**Don't** read the schedule table row by row.

### 5:45–8:30 — Tab 5: Machine Learning (the core — spend the time here)

#### 5:45–6:45 — Athlete Classification
**Do:**
1. Stay on "Athlete Classification". Model dropdown = **Model A**.
2. Fill the form with the real Biles row from the dataset:
   - Age: `27` · Height: *(leave empty)* · Gender: `Female`
   - Country/NOC: `USA` · Discipline: `Artistic Gymnastics`
   - Function: `Athlete` · Events entered: `7`
3. Click **Predict** → result card shows probability %, threshold 0.40,
   predicted class.
4. Scroll to the **verified metrics table** — point at the random-test vs
   NOC-grouped PR-AUC columns (0.746 vs 0.212).
5. Switch dropdown to **Model B** → country field hides → Predict again
   with same inputs.

**Say:**
> "Model A uses the country code — on a random split it looks great,
> PR-AUC 0.75, but when I validate with GroupKFold so athletes from the
> same country never appear in both train and test, it collapses to 0.21.
> It's memorizing countries, not learning transferable patterns. Model B
> drops the country feature on purpose — weaker on the random test, but it
> degrades gracefully on unseen countries. That's the honest trade-off,
> and it's why I report both numbers."

**Professor should get:** you understand overfitting, group leakage, and
why grouped CV matters — this is the strongest part of the defense.
**Don't** quote the probability as a real win chance — it's an uncalibrated
ranking score.

#### 6:45–7:30 — Athlete Clustering
**Do:**
1. Click the **Athlete Clustering** sub-tab.
2. Show overview text (n=5,078, K=3, silhouette 0.335, PCA 88.7%).
3. Show the **PCA scatter** image → silhouette-by-K chart → profile
   comparison → cluster sizes.
4. Use the **"Inspect a cluster"** dropdown: click Cluster 0, then 2 →
   profile card updates.

**Say:**
> "Unsupervised — no target. Only age, height, and gender, scaled because
> K-Means distance is scale-sensitive. K=2 had the highest silhouette but
> it was just a gender split; K=3 gives readable profiles — a younger
> female-dominated group, a younger taller male group, and an older tallest
> mixed group with the highest medal share. Honest caveat: they mostly
> rediscover sex differences in stature, and only 46% of athletes had both
> measurements."

**Professor should get:** you know silhouette score, why scaling matters,
and why you chose interpretability over a marginally higher score.

#### 7:30–8:15 — Country Medal Regression
**Do:**
1. Click **Country Medal Regression** sub-tab.
2. Show the overview (206 NOCs = 92 medal + 114 zero), metrics table
   (test MAE/RMSE/R² **plus** the CV column).
3. Use the **model dropdown** → switch to "RF (log1p target)" →
   actual-vs-predicted and residual charts update.
4. Show feature importance (n_events 0.26, n_female 0.22, n_athletes 0.19)
   and the limitations note at the bottom.

**Say:**
> "This is regression, not classification — predicting a medal count.
> I corrected the country universe to include all 206 participants, not
> just medal winners. RF with a log-transformed target gets test R² 0.78
> and CV R² around 0.7 — but half the countries won zero medals, so part
> of that score is just predicting zero correctly. And critically: features
> and outcomes are from the same Games, so this explains Paris 2024 — it
> does not forecast LA 2028."

**Professor should get:** you distinguish test vs CV, understand
zero-inflation, and won't overclaim forecasting.

### 8:15–9:00 — Wrap
> "So: a clean pipeline, three honest experiments — classification with a
documented generalization gap, clustering that admits its limits, and a
regression that's explicitly explanatory. All tracked in W&B, all
reproducible from the GitHub repo. Happy to take questions."

---

## 3. Presentation-day setup (PowerShell)

### Local mode (default — no public link)
```powershell
cd C:\Users\Mohamed\OneDrive\Desktop\seds-project
.\.venv\Scripts\python.exe app.py
```
→ opens at http://127.0.0.1:7860

### Public share mode (only if the professor needs the link remotely)
```powershell
cd C:\Users\Mohamed\OneDrive\Desktop\seds-project
$env:GRADIO_SHARE="true"
.\.venv\Scripts\python.exe app.py
```
- The console prints a temporary `https://*.gradio.live` URL — copy it.
- Open that URL in a **second browser window** to verify it loads before
  presenting.
- **Generate it on presentation day** — links expire.
- **The laptop must stay awake, powered, and online** the whole time —
  closing the terminal or losing Wi-Fi kills the link instantly.
- To stop sharing afterwards: `Ctrl+C` the app, then
  `Remove-Item Env:GRADIO_SHARE`.

### Before you present
- [ ] `python -m app.smoke_test` → all pass
- [ ] Launch app, click through all 5 tabs once
- [ ] Browser zoom ~110–125% so charts are readable from the back row
- [ ] Close OneDrive sync prompts; disable sleep: `powercfg /change standby-timeout-ac 0`
- [ ] Phone hotspot as backup internet if venue Wi-Fi is unreliable
- [ ] Screenshots ready (see §5)

---

## 4. Failure-recovery plan

| Problem | What to do |
|---|---|
| App won't start | Check you're in project root; run smoke test; confirm `.venv` exists. Fall back to screenshots. |
| Model fails to load | Check `models/*.joblib` exist (96 MB RF — LFS files; if cloned fresh, `git lfs pull`). Screenshots of the ML tab cover this. |
| A chart is blank | Wait ~5 s (lazy artifact load); refresh once. If still blank, switch to the saved PNG/tab screenshot. |
| Internet drops (share mode) | Link dies — switch to **local mode on the projector** (`app.py` without `GRADIO_SHARE`) and demo from your own screen. |
| Professor can't open the link | Likely expired or laptop slept — regenerate on the spot or screen-share locally. |
| Demo runs long | Skip Tab 2 treemap hover detail and the regression residuals chart; keep classification + clustering (the strongest parts). |
| Anything crashes mid-demo | `Ctrl+C`, relaunch `app.py` (takes ~15 s), or present from screenshots — the narrative doesn't depend on live clicks. |

### Screenshots to capture manually (backup deck)
1. Overview tab with France filter applied.
2. Global tab choropleth.
3. Athlete profile card for BILES Simone.
4. Schedule Gantt + venue map.
5. ML classification result card + metrics table.
6. Clustering PCA image + silhouette chart.
7. Regression metrics table.

---

## 5. Closing statement (~40 s)

> "To sum up: I built a full pipeline from raw Olympic CSVs to a live
> dashboard, ran three ML experiments — medalist classification, athlete
> clustering, and country medal regression — and tracked everything in
> Weights & Biases. The most important finding isn't a single accuracy
> number — it's that honest evaluation changes the story: our best model
> looks great on a random split but reveals it was memorizing countries
> under stricter validation, and our regression explains Paris 2024 without
> pretending to predict the future. The limitations are real — one Games
> edition, lots of missing data, a small country-level sample — and the
> GitHub repo documents every one of them along with how to improve them.
> Thank you — questions?"
