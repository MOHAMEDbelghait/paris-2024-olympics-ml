# Task 13.6.1 — Optional Public Gradio Sharing

Date: 2026-12-31. Change: `app.py` only — no dashboard/component/model changes.

## What was added

`app.py` now reads an optional `GRADIO_SHARE` environment variable:

- **Unset / any other value** → `share=False` (existing local-only behavior,
  unchanged default).
- **`true`, `1`, or `yes`** (case-insensitive, whitespace-tolerant) →
  `share=True`, producing a temporary public `*.gradio.live` link.

Existing `PORT` and `GRADIO_SERVER_NAME` behavior is preserved.

## Launch commands (PowerShell)

**Normal local mode (default):**

```powershell
.\.venv\Scripts\python.exe app.py
```

→ http://127.0.0.1:7860 — no public link.

**Presentation sharing mode:**

```powershell
$env:GRADIO_SHARE="true"
.\.venv\Scripts\python.exe app.py
```

→ prints a temporary public URL in the console.

To turn sharing off again in the same terminal:

```powershell
Remove-Item Env:GRADIO_SHARE
```

## Important usage notes

- **Generate the link on presentation day** — Gradio share links are
  temporary and expire; an old link will not work.
- The **laptop must stay running, awake, and connected to the internet** the
  entire time the link is in use — closing the terminal or losing Wi-Fi
  kills the public link instantly.
- The share link exposes the dashboard publicly (read-only analytics +
  interactive prediction form). No credentials or API keys are used or
  exposed by the app.
- No Hugging Face Space is required for this; `share=True` uses Gradio's
  own tunnel.

## Verification performed

- Share-flag parsing unit-checked for `true/1/yes` (any case) vs
  unset/false/0/no.
- `import app` does not launch (launch only under `__main__`).
- Fresh local launch without the env var: HTTP 200 on :7860.
- `python -m app.smoke_test` → all tests pass.
- No public link was generated during testing.

## Git status

`app.py` modified in the working tree — **not committed** (per instructions).
