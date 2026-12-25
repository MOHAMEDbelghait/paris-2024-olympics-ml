"""Loaders for the raw Paris 2024 Olympic CSV files.

All loaders return pandas DataFrames with consistent identifier dtypes
(codes as ``str``) so cross-table joins behave predictably.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pandas as pd

from . import config


def _safe_literal_eval(value):
    """Parse a stringified Python list (e.g. ``"['Wrestling']"``).

    Returns the parsed object, or ``None`` when the value is missing or
    cannot be parsed. Never raises — malformed values become ``None`` so
    callers can count them separately.
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (list, tuple)):
        return list(value)
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None
    try:
        parsed = ast.literal_eval(text)
    except (ValueError, SyntaxError, MemoryError, RecursionError):
        return None
    if isinstance(parsed, (list, tuple)):
        return list(parsed)
    # Scalar values are wrapped so downstream code always sees a list
    return [parsed]


def load_raw(table: str) -> pd.DataFrame:
    """Load a raw CSV by table name (key of ``config.RAW_FILES``)."""
    path = config.RAW_DIR / config.RAW_FILES[table]
    if not path.exists():
        raise FileNotFoundError(f"Raw file not found: {path}")
    return pd.read_csv(path)


def load_athletes() -> pd.DataFrame:
    """Load athletes.csv with ``code`` kept as string."""
    return pd.read_csv(config.RAW_DIR / config.RAW_FILES["athletes"],
                       dtype={"code": str})


def load_medallists() -> pd.DataFrame:
    """Load medallists.csv with athlete/team codes as strings."""
    return pd.read_csv(
        config.RAW_DIR / config.RAW_FILES["medallists"],
        dtype={"code_athlete": str, "code_team": str},
    )


def load_medals() -> pd.DataFrame:
    """Load medals.csv with ``code`` (athlete OR team code) as string."""
    return pd.read_csv(config.RAW_DIR / config.RAW_FILES["medals"],
                       dtype={"code": str})


def load_teams() -> pd.DataFrame:
    """Load teams.csv (``code`` is already read as string)."""
    return pd.read_csv(config.RAW_DIR / config.RAW_FILES["teams"],
                       dtype={"code": str})


def load_coaches() -> pd.DataFrame:
    """Load coaches.csv with ``code`` as string."""
    return pd.read_csv(config.RAW_DIR / config.RAW_FILES["coaches"],
                       dtype={"code": str})


def load_nocs() -> pd.DataFrame:
    """Load nocs.csv (all code-like columns as string)."""
    return pd.read_csv(config.RAW_DIR / config.RAW_FILES["nocs"],
                       dtype={"code": str})


def load_events() -> pd.DataFrame:
    return pd.read_csv(config.RAW_DIR / config.RAW_FILES["events"])


def load_medals_total() -> pd.DataFrame:
    return pd.read_csv(config.RAW_DIR / config.RAW_FILES["medals_total"],
                       dtype={"country_code": str})


def load_schedules() -> pd.DataFrame:
    return pd.read_csv(config.RAW_DIR / config.RAW_FILES["schedules"])


def load_schedules_preliminary() -> pd.DataFrame:
    return pd.read_csv(
        config.RAW_DIR / config.RAW_FILES["schedules_preliminary"],
        dtype={"team_1_code": str, "team_2_code": str},
    )


def load_venues() -> pd.DataFrame:
    return pd.read_csv(config.RAW_DIR / config.RAW_FILES["venues"])


def load_results() -> pd.DataFrame:
    """Load and concatenate all per-sport files under results/.

    Adds a ``sport`` column derived from the file name so rows can be
    filtered/grouped without keeping 46 separate frames.
    """
    frames = []
    for path in sorted(config.RESULTS_DIR.glob("*.csv")):
        df = pd.read_csv(path, dtype=str)
        df["sport"] = path.stem
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def list_raw_tables() -> list[str]:
    """Return the table names defined in config.RAW_FILES."""
    return list(config.RAW_FILES.keys())
