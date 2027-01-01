"""Optional W&B inference monitoring for the classification tab (Task 13.9).

Privacy-first design:
- Logging is OFF unless WANDB_LOG_INFERENCE is "1"/"true"/"yes".
- Events contain ONLY coarse categorical/binned features — never names,
  athlete codes, free text, or raw continuous measurements.
- If W&B is unavailable or unauthenticated, everything degrades gracefully:
  predictions still work, status reports "disabled/unavailable".

W&B configuration (all optional, env-var only — no credentials in code):
- WANDB_API_KEY    : standard wandb auth (or existing `wandb login` session)
- WANDB_ENTITY     : defaults to the logged-in entity
- WANDB_PROJECT    : defaults to "paris-2024-olympics-ml"
- WANDB_LOG_INFERENCE: "1"/"true"/"yes" enables live logging
"""
import atexit
import os
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timezone

_TRUTHY = {"1", "true", "yes"}
_FLUSH_EVERY = 25          # aggregate+table flush cadence (events)
_MAX_EVENTS = 500          # in-memory ring buffer for the W&B table

_lock = threading.Lock()
_run = None                # wandb.Run or None
_run_state = "unknown"     # unknown | disabled | unavailable | online
_events = deque(maxlen=_MAX_EVENTS)
_seq = 0
_feedback = {}             # event_id -> +1 / -1
_last_event_id = None


def _env_flag(name):
    return os.environ.get(name, "").strip().lower() in _TRUTHY


def enabled():
    return _env_flag("WANDB_LOG_INFERENCE")


def project():
    return os.environ.get("WANDB_PROJECT", "paris-2024-olympics-ml")


def _ensure_run():
    """Lazily create the monitoring run once. Never raises."""
    global _run, _run_state
    if _run is not None or _run_state in ("disabled", "unavailable"):
        return _run
    if not enabled():
        _run_state = "disabled"
        return None
    try:
        import wandb
        entity = os.environ.get("WANDB_ENTITY") or None
        kwargs = dict(project=project(), entity=entity,
                      job_type="inference-monitoring", name="live_inference_v1",
                      config={"privacy": "coarse bins only; no names/IDs/free text",
                              "source": "Gradio classification tab"})
        try:
            _run = wandb.init(settings=wandb.Settings(start_method="thread"),
                              **kwargs)
        except Exception:
            _run = wandb.init(**kwargs)
        _run_state = "online"
    except Exception:
        _run = None
        _run_state = "unavailable"
    return _run


def status():
    """Human-readable monitoring status for the dashboard."""
    global _run_state
    if not enabled():
        return ("Inference logging: **disabled** (set `WANDB_LOG_INFERENCE=1` "
                "to enable). Predictions work normally without it.")
    run = _ensure_run()
    n = len(_events)
    if run is None:
        return ("Inference logging: **enabled but unavailable** — W&B "
                "authentication missing or unreachable. Predictions are "
                "unaffected.")
    return (f"Inference logging: **active** - W&B project `{project()}` "
            f"(run `live_inference_v1`). {n} event(s) buffered this session.")


# ------------------------------------------------------------- binning helpers

def age_bin(age):
    try:
        a = float(age)
    except (TypeError, ValueError):
        return "unknown"
    for lo, hi, label in [(0, 17, "<18"), (18, 25, "18-25"), (26, 35, "26-35"),
                          (36, 50, "36-50"), (51, 200, ">50")]:
        if lo <= a <= hi:
            return label
    return "unknown"


def height_bin(height):
    try:
        h = float(height)
    except (TypeError, ValueError):
        return "missing"
    for lo, hi, label in [(0, 159, "<160"), (160, 174, "160-174"),
                          (175, 189, "175-189"), (190, 300, ">=190")]:
        if lo <= h <= hi:
            return label
    return "missing"


def _coarse_features(model_key, age, height, gender, country, discipline,
                     function):
    """Anonymous, coarse-grained feature snapshot — safe to log."""
    return {
        "age_bin": age_bin(age),
        "height_bin": height_bin(height),
        "gender": str(gender) if gender else "unknown",
        "country_code": str(country) if country else "none",
        "discipline": str(discipline) if discipline else "unknown",
        "function": str(function) if function else "unknown",
    }


def log_prediction(model_key, probability, predicted, threshold,
                   latency_ms, age, height, gender, country, discipline,
                   function):
    """Record one anonymous inference event. Returns the event id (or None
    when logging produced no event — still safe to use for feedback)."""
    global _seq, _last_event_id
    with _lock:
        _seq += 1
        event_id = f"evt-{uuid.uuid4().hex[:12]}"
        _last_event_id = event_id
        event = {
            "event_id": event_id,
            "seq": _seq,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "model": model_key,
            "predicted_class": int(predicted),
            "probability": round(float(probability), 4),
            "threshold": float(threshold),
            "latency_ms": round(float(latency_ms), 2),
            **_coarse_features(model_key, age, height, gender, country,
                               discipline, function),
        }
        _events.append(event)

    run = _ensure_run()
    if run is None:
        return event_id
    try:
        run.log({
            "inference/probability": event["probability"],
            "inference/predicted_medalist": event["predicted_class"],
            "inference/latency_ms": event["latency_ms"],
            f"inference/model_{model_key}": 1,
        }, step=_seq)
    except Exception:
        pass
    if len(_events) % _FLUSH_EVERY == 0:
        _flush_table(run)
    return event_id


def _flush_table(run):
    """Push the buffered window of events as a W&B table + distribution
    summary metrics. Descriptive only — NOT formal drift detection."""
    try:
        import pandas as pd
        import wandb
        df = pd.DataFrame(list(_events))
        tbl = wandb.Table(columns=list(df.columns))
        for _, r in df.iterrows():
            tbl.add_data(*[None if pd.isna(v) else v for v in r])
        # distribution summary metrics (counts per bin, this session)
        metrics = {
            "monitor/events_total": int(len(df)),
            "monitor/predicted_medalist_count": int(df["predicted_class"].sum()),
            "monitor/mean_probability": round(float(df["probability"].mean()), 4),
            "monitor/mean_latency_ms": round(float(df["latency_ms"].mean()), 2),
        }
        for col in ("age_bin", "height_bin", "gender", "discipline",
                    "country_code", "function", "model"):
            for val, cnt in df[col].value_counts().items():
                metrics[f"monitor/{col}={val}"] = int(cnt)
        # probability histogram (fixed bins) for distribution monitoring
        probs = df["probability"].clip(0, 1)
        hist, edges = __import__("numpy").histogram(probs, bins=10, range=(0, 1))
        for i, cnt in enumerate(hist):
            metrics[f"monitor/prob_bin_{i}"] = int(cnt)
        fb = pd.Series(_feedback)
        metrics["monitor/feedback_positive"] = int((fb == 1).sum())
        metrics["monitor/feedback_negative"] = int((fb == -1).sum())
        metrics["monitor/feedback_response_rate"] = (
            round(len(fb) / max(len(df), 1), 4))
        run.log({"inference_events": tbl, **metrics})
    except Exception:
        pass


def submit_feedback(value):
    """Attach optional +/- feedback to the most recent prediction event.
    value: 1 (positive), -1 (negative), or 0/None (no feedback — ignored)."""
    global _last_event_id
    try:
        v = int(value)
    except (TypeError, ValueError):
        return False
    if v not in (1, -1):
        return False
    with _lock:
        if _last_event_id is None:
            return False
        _feedback[_last_event_id] = v
    run = _ensure_run()
    if run is not None:
        try:
            run.log({"monitor/last_feedback": v}, step=_seq)
        except Exception:
            pass
    return True


def feedback_summary():
    """Counts for UI display."""
    pos = sum(1 for v in _feedback.values() if v == 1)
    neg = sum(1 for v in _feedback.values() if v == -1)
    return pos, neg, len(_feedback)


def close():
    """Flush and finish the W&B run on process exit. Safe to call anytime."""
    global _run
    run, _run = _run, None
    if run is not None:
        try:
            _flush_table(run)
            run.finish()
        except Exception:
            pass


atexit.register(close)


def reset_for_tests():
    """Test hook: clear in-memory state (does not touch W&B)."""
    global _run, _run_state, _seq, _last_event_id
    with _lock:
        _events.clear()
        _feedback.clear()
        _seq = 0
        _last_event_id = None
    _run = None
    _run_state = "unknown"
