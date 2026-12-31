r"""Entry point for the Paris 2024 Olympics analytics dashboard.

Run locally:
    .\.venv\Scripts\python.exe app.py

On Hugging Face Spaces the platform injects PORT (default 7860) and expects
the app to bind 0.0.0.0; both are overridable via environment variables.
"""
import os

import gradio as gr

from app.dashboard import build_dashboard

SHARE_VALUES = {"true", "1", "yes"}

if __name__ == "__main__":
    demo = build_dashboard()
    share = os.environ.get("GRADIO_SHARE", "").strip().lower() in SHARE_VALUES
    demo.launch(
        server_name=os.environ.get("GRADIO_SERVER_NAME", "127.0.0.1"),
        server_port=int(os.environ.get("PORT", "7860")),
        share=share,
        theme=gr.themes.Soft(), css=demo._dashboard_css)
