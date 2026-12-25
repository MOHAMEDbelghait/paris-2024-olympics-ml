"""Cleaning and transformation functions for the Paris 2024 dataset.

Each ``clean_*`` function takes a raw DataFrame and returns a cleaned copy.
No function invents data: unparseable values become ``NaN``/``None`` and are
counted in the returned stats dict when relevant.
"""

from __future__ import annotations

import pandas as pd

from . import config
from .data_loader import _safe_literal_eval

# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def _parse_list_column(df: pd.DataFrame, column: str) -> tuple[pd.DataFrame, dict]:
    """Parse a stringified-list column into a real list column.

    Returns (df, stats) where stats records how many values failed parsing.
    """
    stats = {"unparseable": 0}
    parsed = df[column].apply(_safe_literal_eval)
    non_null = df[column].notna() & (df[column].astype(str).str.strip() != "")
    stats["unparseable"] = int((non_null & parsed.isna()).sum())
    df = df.copy()
    df[column] = parsed
    return df, stats


def _parse_dates(series: pd.Series, utc: bool = False) -> pd.Series:
    """Parse dates, optionally normalizing to UTC for comparison."""
    return pd.to_datetime(series, errors="coerce", utc=utc)


# ---------------------------------------------------------------------------
# Per-table cleaners
# ---------------------------------------------------------------------------


def clean_athletes(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean athletes.csv.

    - height/weight: 0.0 means 'not reported' -> NaN
    - birth_date -> birth_date_dt, age_years (age on 2024-07-26)
    - disciplines/events -> parsed lists
    """
    stats = {}
    df = df.copy()

    # Anthropometrics: zero = missing (verified in EDA)
    for col in ("height", "weight"):
        zeros = int((df[col] == 0).sum())
        df.loc[df[col] == 0, col] = pd.NA
        stats[f"{col}_zero_to_na"] = zeros

    # Dates & age
    df["birth_date_dt"] = _parse_dates(df["birth_date"])
    ref = pd.Timestamp(config.OLYMPICS_REFERENCE_DATE)
    df["age_years"] = (
        (ref - df["birth_date_dt"]).dt.days / 365.25
    ).round(1)
    stats["birth_date_unparsed"] = int(df["birth_date_dt"].isna().sum())

    # List-like columns
    for col in ("disciplines", "events"):
        df, st = _parse_list_column(df, col)
        stats[f"{col}_parse_failures"] = st["unparseable"]

    # String cleanup for categorical fields
    for col in ("gender", "function", "country_code", "country", "country_long",
                "nationality", "nationality_code"):
        df[col] = df[col].astype("string")

    return df, stats


def clean_medallists(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean medallists.csv.

    - code_athlete/code_team/country codes -> string
    - medal_date -> datetime
    - is_medallist is already bool; keep as-is (semantics documented, not changed)
    """
    stats = {}
    df = df.copy()

    for col in ("country_code", "nationality_code", "team_gender",
                "discipline", "event_type", "code_team"):
        if col in df.columns:
            df[col] = df[col].astype("string")

    df["medal_date_dt"] = _parse_dates(df["medal_date"])
    stats["medal_date_unparsed"] = int(df["medal_date_dt"].isna().sum())

    df["birth_date_dt"] = _parse_dates(df["birth_date"])

    # medal_code is a float with 1 null -> nullable integer
    df["medal_code"] = df["medal_code"].astype("Int64")

    return df, stats


def clean_medals(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean medals.csv.

    NOTE: ``code`` mixes athlete codes and team codes. Both are kept as
    strings; downstream joins must try athletes first, then teams.
    """
    stats = {}
    df = df.copy()
    df["code"] = df["code"].astype("string")
    df["country_code"] = df["country_code"].astype("string")
    df["medal_date_dt"] = _parse_dates(df["medal_date"])
    stats["medal_date_unparsed"] = int(df["medal_date_dt"].isna().sum())
    df["medal_code"] = df["medal_code"].astype("Int64")
    return df, stats


def clean_teams(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean teams.csv. athletes_codes/coaches_codes left as strings
    (delimited lists; parsed on demand by consumers)."""
    df = df.copy()
    df["code"] = df["code"].astype("string")
    df["country_code"] = df["country_code"].astype("string")
    df["disciplines_code"] = df["disciplines_code"].astype("string")
    return df, {}


def clean_coaches(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = df.copy()
    df["code"] = df["code"].astype("string")
    df["country_code"] = df["country_code"].astype("string")
    df["birth_date_dt"] = _parse_dates(df["birth_date"])
    return df, {"birth_date_unparsed": int(df["birth_date_dt"].isna().sum())}


def clean_nocs(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = df.copy()
    df["code"] = df["code"].astype("string")
    return df, {}


def clean_events(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    return df.copy(), {}


def clean_medals_total(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = df.copy()
    df["country_code"] = df["country_code"].astype("string")
    return df, {}


def clean_schedules(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean schedules.csv.

    - Removes exact duplicate rows (8 found in raw data).
    - Parses start_date/end_date (tz-aware, UTC+02:00).
    """
    stats = {}
    df = df.copy()

    n_before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    stats["duplicates_removed"] = n_before - len(df)

    df["start_date_dt"] = _parse_dates(df["start_date"])
    df["end_date_dt"] = _parse_dates(df["end_date"])
    stats["start_date_unparsed"] = int(df["start_date_dt"].isna().sum())
    stats["end_date_unparsed"] = int(df["end_date_dt"].isna().sum())
    stats["status_counts"] = df["status"].value_counts(dropna=False).to_dict()

    for col in ("venue_code", "discipline_code", "location_code",
                "gender", "event_type", "status"):
        df[col] = df[col].astype("string")

    return df, stats


def clean_schedules_preliminary(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean schedules_preliminary.csv (preliminary/bracket schedule)."""
    df = df.copy()
    df["date_start_dt"] = _parse_dates(df["date_start_utc"], utc=True)
    df["date_end_dt"] = _parse_dates(df["date_end_utc"], utc=True)
    return df, {"date_start_unparsed": int(df["date_start_dt"].isna().sum())}


def clean_venues(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean venues.csv: parse sports list, dates."""
    stats = {}
    df = df.copy()
    df, st = _parse_list_column(df, "sports")
    stats["sports_parse_failures"] = st["unparseable"]
    df["date_start_dt"] = _parse_dates(df["date_start"], utc=True)
    df["date_end_dt"] = _parse_dates(df["date_end"], utc=True)
    stats["dates_unparsed"] = int(df["date_start_dt"].isna().sum())
    return df, stats


def clean_results(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Results are already tidy per-sport long rows; just tidy dtypes."""
    df = df.copy()
    for col in ("participant_code", "participant_country_code", "sport"):
        if col in df.columns:
            df[col] = df[col].astype("string")
    return df, {}


# Registry: table name -> (loader name in data_loader, cleaner)
PIPELINE = {
    "athletes": ("load_athletes", clean_athletes),
    "coaches": ("load_coaches", clean_coaches),
    "teams": ("load_teams", clean_teams),
    "events": ("load_events", clean_events),
    "medals": ("load_medals", clean_medals),
    "medallists": ("load_medallists", clean_medallists),
    "medals_total": ("load_medals_total", clean_medals_total),
    "nocs": ("load_nocs", clean_nocs),
    "schedules": ("load_schedules", clean_schedules),
    "schedules_preliminary": ("load_schedules_preliminary", clean_schedules_preliminary),
    "venues": ("load_venues", clean_venues),
    "results": (None, clean_results),  # special-cased (directory load)
}
