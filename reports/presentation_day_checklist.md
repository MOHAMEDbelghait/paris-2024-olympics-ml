# Presentation Day Checklist

## Night before
- [ ] `cd C:\Users\Mohamed\OneDrive\Desktop\seds-project`
- [ ] `.\.venv\Scripts\python.exe -m app.smoke_test` → "All smoke tests passed."
- [ ] Launch `.\.venv\Scripts\python.exe app.py`, click through all 5 tabs once, then close.
- [ ] Capture backup screenshots (see runbook §4): Overview+France filter, choropleth, Biles profile, Gantt/map, ML result card + metrics, clustering PCA/silhouette, regression metrics.
- [ ] Read `reports/project_technical_qa.md` once — especially grouped CV, K=3, zero-inflation.
- [ ] Charge laptop to 100%; pack charger.

## Morning of
- [ ] Laptop plugged in; sleep disabled (`powercfg /change standby-timeout-ac 0`).
- [ ] Reliable internet confirmed (venue Wi-Fi + phone hotspot as backup).
- [ ] Browser open with http://127.0.0.1:7860 bookmarked; zoom ~110–125%.
- [ ] GitHub repo link handy: https://github.com/MOHAMEDbelghait/paris-2024-olympics-ml
- [ ] Decide: local-only demo OR share link. If sharing, generate the link **on the day** — it expires.

## 30 min before
- [ ] Launch the app; verify all 5 tabs render.
- [ ] Rehearse the Biles prediction inputs once (Age 27, Female, USA, Artistic Gymnastics, Athlete, 7 events, height empty).
- [ ] Test filter demo: Country = France → Clear filters.
- [ ] If using share mode: `$env:GRADIO_SHARE="true"` then launch; copy the `*.gradio.live` URL; verify it loads in a second browser.

## During
- [ ] Follow runbook timings; skip optional detail if running long (priority: classification → clustering → regression).
- [ ] Never call a probability a "win chance"; never call regression a forecaster.
- [ ] Laptop stays awake + online if the share link is live.

## After
- [ ] `Ctrl+C` the app; `Remove-Item Env:GRADIO_SHARE` if it was set.
- [ ] Note any questions asked → review `project_technical_qa.md` for gaps.
