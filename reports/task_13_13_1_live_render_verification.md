# Task 13.13.1 — Live Render Deployment Verification

Date: 2027-01-01. Remote integration test against the public URL from the
Windows dev machine. Verification only — no code/config changes.

**URL:** https://paris-2024-olympics-ml.onrender.com/
**Verdict: PARTIALLY WORKING** — dashboard and all non-RF-Model-A features
work; **Model A (Random Forest) crashes the free instance (OOM)**.

## 1. HTTP availability

| Endpoint | Status | Time | Content-Type |
|---|---|---|---|
| `GET /` | 200 | ~0.17–0.31 s | text/html (real Gradio app, correct title) |
| `GET /gradio_api/info` | 200 | ~0.22 s | application/json (19 named endpoints) |
| `GET /config` | 200 | ~0.15 s | application/json |

Cold start / crash recovery observed: after each Model-A-induced crash the
service returned **502 for ~60–90 s**, then Render restarted it and it
returned 200 (twice reproduced).

## 2. Gradio API verification

`gradio_client.Client.view_api()` connected successfully — 19 named
endpoints, including `/update`, `/_do_search`, `/_show_profile`,
`/_ml_model_change`, `/_ml_predict_ui`, `/_cluster_profile_html`,
`/_reg_plots`, `/lambda`, `/lambda_1`. The medal-type filter is exposed as a
**Checkboxgroup** (Task 13.10 change live). Endpoint schemas match local.

## 3. Classification models

| Model | Result |
|---|---|
| **A** (RF+country, inputs: 27.4y, no height, F, USA, Artistic Gymnastics, Athlete, 7 events) | **FAILED — server died mid-request (~15 s, CancelledError), then 502s** |
| **B** (LogReg, same inputs, country=USA placeholder) | **WORKED — 13.2 s, p=0.656** (≥0.50 → medalist); service stayed up (200 after) |

Model A failure reproduced **twice**: request accepted → joblib load/predict
→ process killed → ~90 s of 502 → auto-restart. Consistent with OOM on the
512 MB free instance (local peak was ~417 MB before HTTP-server overhead;
Linux RF-in-memory footprint plus Gradio server likely exceeds 512 MB).

Model B note: the `country` param must be a valid NOC code even though the
feature is unused (empty string rejected by dropdown validation) — same
behavior as the UI, which always submits a selected value.

## 4. Dashboard sections

- `/update` (global filters → all tab outputs): **OK**, 20 outputs, 2.5 s.
- Athlete search "BILES": **OK** (7.4 s cold, → BILES Simone).
- Cluster profile (cluster 1): **OK** (0.3 s, HTML card).
- Regression plots (Linear Regression): **OK** (0.3 s, plotly dicts).
- All five tabs and three ML subsections exist in `/gradio_api/info`.

## 5. Resource/stability observations

- **HTTP 5xx:** repeated 502 windows only after Model A predictions.
- **Crashes/restarts:** 2 observed, both triggered by Model A inference.
- **Model loading:** Model B loads fine; Model A load is the fatal step.
- **Missing files:** none observed (all data/report/figure artifacts served).
- **W&B:** monitoring status correctly reports **disabled**; predictions work
  without it; zero W&B events created.
- Memory metrics are behind Render authentication — **not measured remotely**;
  cannot claim a stable memory profile.

## 6. Errors & limitations

- Model A OOM on Render Free — the 96 MB RF artifact does not fit in 512 MB
  alongside the running app.
- 0.1 CPU makes first calls slow (search 7.4 s cold).
- Free-tier sleep after 15 min idle + ~1 min wake applies (not exercised —
  no uptime pings configured, per constraints).

## 7. Final verdict

**Partially working.** Suitable for demonstrating Overview, Global &
Continental, Athlete Profiles, Competition Arena, clustering, regression,
and Model B — **not suitable for the Model A classification demo**, which
crashes the instance. For the presentation, use the local app or the
Cloudflare tunnel (both verified working with both models), or a paid
Render plan (>512 MB) if hosting is required.
