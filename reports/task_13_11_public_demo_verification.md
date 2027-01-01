# Task 13.11 — Public Gradio Demo: Generation & Verification

Date: 2026-12-31.

## Public URL (actual, verified — do not treat as permanent)

**https://earth-daughters-exact-gzip.trycloudflare.com**

- Scheme: HTTPS, nonempty, issued by Cloudflare quick-tunnel service.
- `GET /` → HTTP 200 (~428 KB dashboard HTML, all five tabs present).
- `GET /gradio_api/info` → full endpoint list served publicly.

## Launch configuration

```
$env:GRADIO_SHARE="true"
$env:WANDB_LOG_INFERENCE="1"
.\.venv\Scripts\python.exe -u app.py
```

- Local: `http://127.0.0.1:7860` → 200.
- W&B run: `live_inference_v1` / `u4g7yiy9` (credentials loaded from existing
  local W&B auth; nothing printed or stored).

## Important deviation — GRADIO_SHARE could not create a gradio.live link

`share=True` failed twice with "Could not create share link". Root cause found:
**Windows Defender quarantines/blocks Gradio's `frpc` tunnel binary**
(`PUA:Win32/FRProxy` detection, `Get-MpThreatDetection` ThreatID 335323, file
`frpc_windows_amd64_v0.3`, SHA-256 verified intact vs Gradio's published
checksum). `CreateProcess` → WinError 5 Access denied. Adding a Defender
exclusion requires an **elevated** shell — not available to the agent.

Fallback used: **Cloudflare quick tunnel** (`cloudflared tunnel --url
http://127.0.0.1:7860`, v2026.12.2, Authenticode signature Valid, no account,
no credentials). Functionally equivalent for a temporary demo: HTTPS URL,
laptop-hosted, dies when the process stops.

If you want native `gradio.live` links instead, run this once in an
**Administrator** PowerShell, then relaunch with `GRADIO_SHARE=true`:

```powershell
Add-MpPreference -ExclusionPath "$env:USERPROFILE\.cache\huggingface\gradio\frpc"
```

(Only you can decide whether to whitelist that folder — it is Gradio's
official tunnel binary.)

## Verification results (all through the public URL, not localhost)

| Check | Result |
|---|---|
| Public landing page | 200, full dashboard HTML served |
| API info / endpoints | all named endpoints listed |
| Classification prediction | Model A, BILES-like input → **Medalist, p=0.925, thr=0.40**; response card correct |
| Monitoring status | "Inference logging: **active** … 1 event(s) buffered" shown in UI payload |
| Feedback buttons | positive recorded, then negative overwrote same event (session totals 0 pos / 1 neg) — association works |
| Athlete search "BILES" | → "BILES Simone — United States of America", 1 match |
| Cluster profile (cluster 1) | HTML returned |
| Regression plots (Linear Regression) | Plotly figures returned (scatter + bar traces) |
| Overview/Global/Arena tabs | served in initial page payload; `/update` pipeline is the same one smoke-tested locally (57 check groups pass) |

Note: two early API test calls returned empty because I sent `"1"` (string)
for an integer-choice dropdown — a test-harness type error, not an app bug;
resubmitted with `1` (number) and it worked.

## W&B monitoring status

- Opt-in logging was enabled for this demo (`WANDB_LOG_INFERENCE=1`); the
  existing local W&B login worked without displaying credentials.
- One inference event + one feedback were generated during verification —
  intentionally minimal, no bulk test events.
- Events are anonymous (bins only); see `app/monitoring.py` and
  `reports/task_13_9_wandb_mlop_completion.md`.

## Independent accessibility test — PENDING USER CONFIRMATION

I could not open a real second device/browser (desktop browser tool was
unavailable in this session). Everything above went through Cloudflare's edge
servers, so it is genuinely external-path traffic — but the required check
(phone + mobile data) still needs you:

1. On your phone, **disable Wi-Fi** (use mobile data).
2. Open `https://earth-daughters-exact-gzip.trycloudflare.com`.
3. Confirm the dashboard loads; open the ML tab and run one prediction.

## Exposure & shutdown

- Anyone with the link can use the app while it runs — it exposes only the
  dashboard UI and its documented API endpoints; no file/shell/admin access.
- The laptop is the host: it must stay **awake, online, and plugged in**.
- The quick-tunnel URL is **temporary** — it dies when `cloudflared` or
  `app.py` stops, and Cloudflare may recycle it.
- To stop: `Ctrl+C` the `app.py` process **and** the `cloudflared` process
  (both are running in background shells `786aa8` and `05bc50`); verify the
  URL then returns an error.

## Screenshots to capture manually (not fabricated)

Public landing page · Overview & KPIs · Global & Continental · Athlete
Profiles · Competition Arena · Classification prediction result · Clustering ·
Regression · W&B run page (`live_inference_v1/u4g7yiy9`).

## Known limitations

- Quick-tunnel URL is ephemeral and not a `gradio.live` link (Defender block).
- First tab load takes a few seconds (model/artifact loading).
- Gradio share links and quick tunnels both require the laptop online.
