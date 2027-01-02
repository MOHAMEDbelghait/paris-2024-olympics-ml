"""Data loading and filtering helpers for the dashboard.

All data comes from the processed parquet tables in data/processed/.
Nothing here modifies source files.
"""
import ast
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"

# Display names for medal types as stored in the data ("Gold Medal" etc.)
MEDAL_TYPES = ["Gold Medal", "Silver Medal", "Bronze Medal"]
MEDAL_SHORT = {"Gold Medal": "Gold", "Silver Medal": "Silver", "Bronze Medal": "Bronze"}

_cache = {}


def _load(name):
    if name not in _cache:
        _cache[name] = pd.read_parquet(PROCESSED / f"{name}.parquet")
    return _cache[name]


def athletes():
    df = _load("athletes")
    if "sports" not in df.columns:
        df["sports"] = df["disciplines"].apply(_parse_list)
        # flatten discipline names -> the 45 sport labels used across the dataset
        df["sports"] = df["sports"].apply(lambda L: set(L) if isinstance(L, list) else set())
    return df


def _parse_list(x):
    """athletes.disciplines/events are stored as JSON-encoded strings."""
    import json
    if isinstance(x, list):
        return x
    if isinstance(x, str):
        try:
            v = json.loads(x)
            return v if isinstance(v, list) else []
        except (ValueError, TypeError):
            try:
                v = ast.literal_eval(x)
                return v if isinstance(v, list) else []
            except (ValueError, SyntaxError):
                return []
    return []


def medallists():
    df = _load("medallists")
    if "sport" not in df.columns:
        df["sport"] = df["discipline"]  # discipline == the 45 sport labels (verified)
    return df


def medals():
    df = _load("medals")
    if "sport" not in df.columns:
        df["sport"] = df["discipline"]
    return df


def medals_total():
    return _load("medals_total")


def events():
    return _load("events")


def nocs():
    return _load("nocs")


# ---------------------------------------------------------------- filters

def filter_options():
    """Return dropdown choices: countries as (label, code), sports, medal types."""
    ath = athletes()
    noc_df = nocs()[nocs()["code"].isin(ath["country_code"].unique())]
    countries = sorted(
        [(r.country_long or r.country or r.code, r.code) for r in noc_df.itertuples()],
        key=lambda t: t[0],
    )
    sports = sorted({s for S in ath["sports"] for s in S})
    return countries, sports


def _nonempty(x):
    return x is not None and len(x) > 0


def athlete_mask(countries, sports, medal_types):
    """Boolean mask over athletes() for the global filters.

    - countries: NOC codes (athletes.country_code)
    - sports: athlete's discipline-derived sport set intersects selection
    - medal_types: if set, keep only athletes with >=1 medallists row of those types
    """
    ath = athletes()
    mask = pd.Series(True, index=ath.index)
    if _nonempty(countries):
        mask &= ath["country_code"].isin(countries)
    if _nonempty(sports):
        sset = set(sports)
        mask &= ath["sports"].apply(lambda S: bool(S & sset))
    if _nonempty(medal_types):
        full = [MEDAL_SHORT_INV[t] for t in medal_types]
        med = medallists()
        ids = set(med.loc[med["medal_type"].isin(full), "code_athlete"])
        mask &= ath["code"].isin(ids)
    return mask


MEDAL_SHORT_INV = {v: k for k, v in MEDAL_SHORT.items()}


def medallists_mask(countries, sports, medal_types):
    med = medallists()
    mask = pd.Series(True, index=med.index)
    if _nonempty(countries):
        mask &= med["country_code"].isin(countries)
    if _nonempty(sports):
        mask &= med["sport"].isin(sports)
    if _nonempty(medal_types):
        mask &= med["medal_type"].isin([MEDAL_SHORT_INV[t] for t in medal_types])
    return mask


def medals_mask(countries, sports, medal_types):
    med = medals()
    mask = pd.Series(True, index=med.index)
    if _nonempty(countries):
        mask &= med["country_code"].isin(countries)
    if _nonempty(sports):
        mask &= med["sport"].isin(sports)
    if _nonempty(medal_types):
        mask &= med["medal_type"].isin([MEDAL_SHORT_INV[t] for t in medal_types])
    return mask


def events_mask(sports):
    """events.parquet has no country/medal attribution -> only sport filter applies."""
    ev = events()
    mask = pd.Series(True, index=ev.index)
    if _nonempty(sports):
        mask &= ev["sport"].isin(sports)
    return mask


# ------------------------------------------------------- geographic layer

_geo = None
_medals_geo = None
_venue_coords = None


def geo_map():
    """NOC code -> continent + ISO3 polygon code (external reference files).

    Cached: the source CSVs are static, and this was previously re-read and
    re-joined on every dashboard render.
    """
    global _geo
    if _geo is None:
        cont = pd.read_csv(PROCESSED.parent / "external" / "noc_continent.csv",
                           dtype=str).set_index("noc_code")
        iso = pd.read_csv(PROCESSED.parent / "external" / "noc_iso3.csv",
                          dtype=str).set_index("noc")
        geo = cont.join(iso[["iso3"]], how="left")
        keep = ["noc_code", "continent_code", "continent_name", "participation", "iso3"]
        _geo = geo.reset_index()[keep]  # 'noc_code' = NOC code (medals.country_code)
    return _geo


def medals_geo():
    """Award-level medals joined with continent + ISO3. iso3 may be NaN for
    non-geographic NOCs (AIN, EOR) — kept for continental analysis, excluded
    from the country polygon map. Cached: callers only filter/read, never mutate."""
    global _medals_geo
    if _medals_geo is None:
        _medals_geo = medals().merge(geo_map(), left_on="country_code",
                                     right_on="noc_code", how="left")
    return _medals_geo


def continent_awards(countries, sports, medal_types):
    """Filtered award-level records with continent labels (for treemap + bars)."""
    g = medals_geo()
    mask = pd.Series(True, index=g.index)
    if _nonempty(countries):
        mask &= g["country_code"].isin(countries)
    if _nonempty(sports):
        mask &= g["sport"].isin(sports)
    if _nonempty(medal_types):
        mask &= g["medal_type"].isin([MEDAL_SHORT_INV[t] for t in medal_types])
    return g[mask]


def unmapped_polygons(g):
    """NOCs in the filtered awards that have a continent but no ISO3 polygon."""
    u = g[g["iso3"].isna() | (g["iso3"] == "")]
    if u.empty:
        return []
    return (u.groupby(["country_code", "country_long"], dropna=False)
             .size().rename("awards").reset_index()
             .sort_values("awards", ascending=False).to_dict("records"))


# ------------------------------------------------------- Task 11.3: athletes

# Paris 2024 reference date used for age_years (verified == birth_date_dt diff)
OLYMPIC_REF_DATE = "2024-07-26"


def athlete_pool(countries, sports, medal_types):
    """Filtered athlete dataframe for the Athlete Profiles tab."""
    ath = athletes()
    return ath[athlete_mask(countries, sports, medal_types)]


def search_athletes(query, countries, sports, medal_types, limit=50):
    """Case-insensitive partial-name search within the filtered pool.
    Returns (matches_df, total_matches). Selection is by unique `code`."""
    pool = athlete_pool(countries, sports, medal_types)
    if not query:
        return pool.head(0), 0
    q = str(query).strip().lower()
    if not q:
        return pool.head(0), 0
    # names are stored "SURNAME Given"; name_tv keeps natural order, so match both
    mask = (pool["name"].str.lower().str.contains(q, regex=False, na=False) |
            pool["name_tv"].str.lower().str.contains(q, regex=False, na=False))
    hits = pool[mask]
    return hits.head(limit), len(hits)


def athlete_profile(code):
    """Full profile dict for one athlete code (codes are unique)."""
    ath = athletes()
    row = ath[ath["code"] == code]
    if row.empty:
        return None
    r = row.iloc[0]
    med = medallists()
    mrows = med[med["code_athlete"] == code]
    medal_types = sorted(set(mrows["medal_type"].dropna())) if len(mrows) else []
    return {
        "code": r["code"], "name": r["name"], "country_code": r["country_code"],
        "country_long": r["country_long"] or r["country"] or r["country_code"],
        "gender": r["gender"], "height_cm": r["height"], "weight_kg": r["weight"],
        "age_years": r["age_years"], "birth_date": r["birth_date"],
        "disciplines": _parse_list(r["disciplines"]),
        "coach_text": _clean_coach(r["coach"]),
        "medal_types": medal_types,
        "is_medallist": bool(len(mrows)),
        "team_squad_only": bool(len(mrows)) and not bool(mrows["is_medallist"].any()),
    }


def _clean_coach(text):
    """Coach field is free text with occasional <br> HTML; strip tags."""
    if not isinstance(text, str) or not text.strip():
        return None
    import re, html
    t = re.sub(r"<br\s*/?>", "; ", text, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = html.unescape(t)
    return re.sub(r"\s+", " ", t).strip(" ;") or None


def athlete_stats_frame(countries, sports, medal_types):
    """Filtered athletes with the columns needed for age/gender charts."""
    cols = ["name", "gender", "age_years", "country_code", "country_long"]
    return athlete_pool(countries, sports, medal_types)[cols]


def gender_distribution(countries, sports, medal_types):
    """Gender counts + percentages over the filtered athlete pool."""
    f = athlete_stats_frame(countries, sports, medal_types)
    vc = f["gender"].fillna("Unknown").value_counts()
    total = int(vc.sum())
    return [(g, int(n), round(100 * n / total, 1) if total else 0.0)
            for g, n in vc.items()], total


# ------------------------------------------------- Task 11.4: schedules/venues

def schedules():
    return _load("schedules")


def venues():
    return _load("venues")


# schedule.venue -> canonical venue name used in venue_coordinates.csv.
# Built from explicit inspection (venue_code <-> venue is 1:1); aliases cover
# naming differences between the schedule feed and the venues reference.
SCHEDULE_VENUE_ALIASES = {
    "Champ-de-Mars Arena": "Champ de Mars Arena",
    "Chateauroux Shooting Ctr": "Chateauroux Shooting Centre",
    "La Chapelle Arena": "Porte de La Chapelle Arena",
    "La Concorde 1": "La Concorde", "La Concorde 2": "La Concorde",
    "La Concorde 3": "La Concorde", "La Concorde 4": "La Concorde",
    "Le Bourget Climbing Venue": "Le Bourget Sport Climbing Venue",
    "Le Golf National": "Golf National",
    "National Velodrome": "Saint-Quentin-en-Yvelines Velodrome",
    "BMX Stadium": "Saint-Quentin-en-Yvelines BMX Stadium",
    "Nautical St - Flat water": "Vaires-sur-Marne Nautical Stadium",
    "Nautical St - White water": "Vaires-sur-Marne Nautical Stadium",
    "Roland-Garros Stadium": "Stade Roland-Garros",
    "South Paris Arena 1": "South Paris Arena",
    "South Paris Arena 4": "South Paris Arena",
    "South Paris Arena 6": "South Paris Arena",
}


def venue_coordinates():
    """Canonical venue -> (lat, lon, note) from data/external/venue_coordinates.csv.
    Cached: static reference file previously re-read on every map render."""
    global _venue_coords
    if _venue_coords is None:
        df = pd.read_csv(PROCESSED.parent / "external" / "venue_coordinates.csv",
                         dtype={"venue": str, "note": str})
        _venue_coords = {r.venue: (r.lat, r.lon, r.note) for r in df.itertuples()}
    return _venue_coords


def schedule_canonical_venue(name):
    """Map a schedules.venue value to the canonical venue name (or None)."""
    if not isinstance(name, str) or not name.strip():
        return None
    return SCHEDULE_VENUE_ALIASES.get(name, name)


def venue_session_counts(sessions):
    """Canonical venue -> session count for a filtered schedule dataframe."""
    s = sessions.copy()
    s["venue_c"] = s["venue"].map(schedule_canonical_venue)
    vc = s["venue_c"].value_counts()
    return {k: int(v) for k, v in vc.items() if isinstance(k, str)}


def schedule_sessions(sports, date_from, date_to, status, venue):
    """Filtered schedule sessions.

    - sports: global sport filter on schedules.discipline (the 45 sport labels;
      the two ceremony rows never match a sport selection).
    - date_from/date_to: 'YYYY-MM-DD' strings compared on schedules.day.
    - status: 'All' or a schedules.status value (FINISHED/CANCELLED/SCHEDULED).
    - venue: 'All venues' or a canonical venue name.
    Country/medal global filters intentionally do NOT apply (sessions have no
    nation attribution) - documented in the data dictionary.
    """
    s = schedules().copy()
    s["venue_c"] = s["venue"].map(schedule_canonical_venue)
    if _nonempty(sports):
        s = s[s["discipline"].isin(sports)]
    d0 = str(date_from or "")[:10]
    d1 = str(date_to or "")[:10]
    if d0:
        s = s[s["day"] >= d0]
    if d1:
        s = s[s["day"] <= d1]
    if status and status != "All":
        s = s[s["status"] == status]
    if venue and venue != "All venues":
        s = s[s["venue_c"] == venue]
    return s
