"""End-to-end data pipeline: load -> clean -> save -> validate -> report.

Run from the project root:

    .venv/Scripts/python src/run_pipeline.py

(or ``python -m src.run_pipeline`` from the project root.)
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

# Allow running as a plain script: ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config, data_loader, preprocessing  # noqa: E402


def _save(df: pd.DataFrame, name: str) -> Path:
    """Write a processed table to data/processed/ (parquet preferred).

    Columns containing Python lists (e.g. parsed ``disciplines``) are
    JSON-encoded for parquet storage; consumers should ``json.loads`` them.
    """
    import json

    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df_out = df.copy()
    for col in df_out.columns:
        if df_out[col].map(lambda v: isinstance(v, list)).any():
            df_out[col] = df_out[col].map(
                lambda v: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v
            )
    if config.PROCESSED_FORMAT == "parquet":
        path = config.PROCESSED_DIR / f"{name}.parquet"
        df_out.to_parquet(path, index=False)
    else:
        path = config.PROCESSED_DIR / f"{name}.csv"
        df_out.to_csv(path, index=False)
    return path


def run_pipeline() -> dict[str, pd.DataFrame]:
    """Load, clean and save every table. Returns {name: cleaned_df}."""
    cleaned: dict[str, pd.DataFrame] = {}
    stats: dict[str, dict] = {}

    for table, (loader_name, cleaner) in preprocessing.PIPELINE.items():
        if table == "results":
            raw = data_loader.load_results()
        else:
            loader = getattr(data_loader, loader_name)
            raw = loader()
        df, st = cleaner(raw)
        cleaned[table] = df
        stats[table] = st
        _save(df, table)
        print(f"[ok] {table}: {len(df)} rows x {df.shape[1]} cols -> "
              f"{config.PROCESSED_DIR / (table + '.' + config.PROCESSED_FORMAT)}")

    return {"data": cleaned, "stats": stats}


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _missing_report(df: pd.DataFrame, threshold: float = 1.0) -> dict:
    miss = (df.isna().mean() * 100).round(1)
    return {col: float(v) for col, v in miss.items() if v >= threshold}


def _fk_match(child: pd.Series, parent: pd.Series, name: str) -> dict:
    parent_set = set(parent.dropna().astype(str))
    child_vals = child.dropna().astype(str)
    matched = child_vals.isin(parent_set)
    return {
        "relationship": name,
        "child_rows": int(len(child_vals)),
        "matched": int(matched.sum()),
        "match_pct": round(100 * matched.mean(), 2) if len(matched) else None,
        "unmatched_examples": child_vals[~matched].unique()[:5].tolist(),
    }


def validate(data: dict[str, pd.DataFrame]) -> dict:
    """Run all validation checks. Returns a structured report dict."""
    athletes = data["athletes"]
    medallists = data["medallists"]
    medals = data["medals"]
    medals_total = data["medals_total"]
    schedules = data["schedules"]
    venues = data["venues"]
    teams = data["teams"]
    nocs = data["nocs"]
    events = data["events"]

    report = {"generated_at": datetime.now(timezone.utc).isoformat(),
              "tables": {}, "relationships": [], "warnings": []}

    # --- per-table summary ---
    for name, df in data.items():
        list_cols = [c for c in df.columns
                     if df[c].map(lambda v: isinstance(v, list)).any()]
        dup_base = df.drop(columns=list_cols) if list_cols else df
        report["tables"][name] = {
            "rows": int(len(df)),
            "cols": int(df.shape[1]),
            "duplicates": int(dup_base.duplicated().sum()),
            "missing_pct_ge_1": _missing_report(df),
        }

    # --- primary key uniqueness ---
    pk_checks = {
        "athletes.code": athletes["code"],
        "coaches.code": data["coaches"]["code"],
        "teams.code": teams["code"],
        "events.event": events["event"],
        "nocs.code": nocs["code"],
        "medallists (code_athlete+event+medal_type)": None,
    }
    for label, series in pk_checks.items():
        if series is None:
            continue
        report["tables"].setdefault("_pk", {})[label] = {
            "unique": int(series.nunique()),
            "rows": int(len(series)),
            "is_unique": bool(series.is_unique),
        }

    # --- foreign keys ---
    report["relationships"].append(
        _fk_match(athletes["country_code"], nocs["code"],
                  "athletes.country_code -> nocs.code"))
    report["relationships"].append(
        _fk_match(medallists["code_athlete"], athletes["code"],
                  "medallists.code_athlete -> athletes.code"))
    report["relationships"].append(
        _fk_match(medallists["code_team"], teams["code"],
                  "medallists.code_team -> teams.code"))
    report["relationships"].append(
        _fk_match(medals["country_code"], nocs["code"],
                  "medals.country_code -> nocs.code"))
    report["relationships"].append(
        _fk_match(medals_total["country_code"], nocs["code"],
                  "medals_total.country_code -> nocs.code"))
    # schedules.venue (name) -> venues.venue (name); venues.csv has no
    # venue_code column, so venue_code cannot be joined directly.
    sched_venue_names = schedules["venue"].dropna().astype(str)
    venue_name_set = set(venues["venue"].dropna().astype(str))
    vmatch = sched_venue_names.isin(venue_name_set)
    report["relationships"].append({
        "relationship": "schedules.venue -> venues.venue (by name)",
        "child_rows": int(len(sched_venue_names)),
        "matched": int(vmatch.sum()),
        "match_pct": round(100 * vmatch.mean(), 2),
        "unmatched_examples": sched_venue_names[~vmatch].unique()[:8].tolist(),
    })
    # medals.code is polymorphic: athlete OR team code
    athletes_codes = set(athletes["code"].dropna())
    teams_codes = set(teams["code"].dropna())
    medal_codes = medals["code"].dropna().astype(str)
    in_athletes = medal_codes.isin(athletes_codes)
    in_teams = medal_codes.isin(teams_codes)
    report["relationships"].append({
        "relationship": "medals.code -> athletes.code OR teams.code (polymorphic)",
        "child_rows": int(len(medal_codes)),
        "matched_athletes": int(in_athletes.sum()),
        "matched_teams": int(in_teams.sum()),
        "matched_total": int((in_athletes | in_teams).sum()),
        "match_pct": round(100 * (in_athletes | in_teams).mean(), 2),
        "unmatched_examples": medal_codes[~(in_athletes | in_teams)].unique()[:5].tolist(),
    })

    # --- special consistency checks ---

    # 1. athletes.country vs nationality
    diff = (athletes["country"].astype(str) != athletes["nationality"].astype(str))
    report["warnings"].append({
        "check": "athletes.country vs athletes.nationality",
        "detail": f"{int(diff.sum())} rows differ (NOC vs citizenship). "
                  "Both columns retained; 'country' = NOC representation.",
    })

    # 2. medals.csv vs medals_total.csv totals
    mt_sum = int(medals_total[["Gold Medal", "Silver Medal", "Bronze Medal"]].sum().sum())
    medal_type_counts = medals["medal_type"].value_counts().to_dict()
    report["warnings"].append({
        "check": "medals.csv vs medals_total.csv",
        "detail": f"medals.csv rows={len(medals)} (by type: {medal_type_counts}); "
                  f"medals_total sums to {mt_sum}. Delta={len(medals) - mt_sum} "
                  "(known: 1 row has null medal_code; verify medal_type coverage).",
    })

    # 3. is_medallist=False rows that still carry a medal_type
    weird = medallists[(~medallists["is_medallist"]) & medallists["medal_type"].notna()]
    report["warnings"].append({
        "check": "medallists.is_medallist semantics",
        "detail": f"{len(weird)} rows have is_medallist=False yet a non-null "
                  f"medal_type (e.g. {weird['event'].unique()[:3].tolist()}). "
                  "Likely team-event members; flag semantics UNRESOLVED - "
                  "do not silently treat as non-medalists.",
        "affected_events": weird["event"].unique().tolist(),
    })

    # 4. schedule venues vs venues.csv
    sched_venues = set(schedules["venue"].dropna().astype(str))
    venue_names = set(venues["venue"].dropna().astype(str))
    venue_tags = set(venues["tag"].dropna().astype(str))
    unmatched = sched_venues - venue_names
    venue_codes = set(schedules["venue_code"].dropna().astype(str))
    report["warnings"].append({
        "check": "schedules.venue vs venues.csv",
        "detail": f"{len(sched_venues)} unique venue names in schedules; "
                  f"{len(venue_names)} in venues.csv; {len(unmatched)} schedule "
                  "venue names do not exactly match venues.csv names "
                  f"(examples: {sorted(unmatched)[:5]}). "
                  f"schedules also carries venue_code ({len(venue_codes)} unique "
                  f"codes e.g. {sorted(venue_codes)[:5]}) which has NO direct "
                  "counterpart column in venues.csv - needs a mapping table.",
    })

    # 5. weight coverage
    w_valid = (athletes["weight"].notna() & (athletes["weight"] > 0)).mean() * 100
    h_valid = (athletes["height"].notna() & (athletes["height"] > 0)).mean() * 100
    report["warnings"].append({
        "check": "anthropometric coverage",
        "detail": f"height valid {h_valid:.1f}%, weight valid {w_valid:.1f}% "
                  "of athletes. Weight is effectively unusable as a feature.",
    })

    # 5b. events.event is not unique; preliminary schedule has duplicates;
    #     suspicious minimum age
    report["warnings"].append({
        "check": "events.event uniqueness",
        "detail": f"events.csv 'event' column has {events['event'].nunique()} "
                  f"unique values over {len(events)} rows - same event name "
                  "appears under multiple sport tags. Use (sport, event) as key.",
    })
    prelim_dups = int(data["schedules_preliminary"].duplicated().sum())
    report["warnings"].append({
        "check": "schedules_preliminary duplicates",
        "detail": f"{prelim_dups} duplicate rows detected (kept as-is; only "
                  "schedules.csv was deduplicated per spec).",
    })
    min_age = athletes["age_years"].min()
    if pd.notna(min_age) and min_age < 15:
        report["warnings"].append({
            "check": "athlete age outliers",
            "detail": f"Minimum derived age is {min_age} years - likely a "
                      "data-entry error in birth_date. Not corrected (raw "
                      "data preserved); flag for review before ML use.",
        })

    # 6. results participant_code system differs from athletes.code
    report["warnings"].append({
        "check": "results participant IDs",
        "detail": "results/*.csv participant_code uses slug IDs "
                  "(e.g. 'ATHX4X400M--GBR01'), NOT athletes.code. Only "
                  "participant_name + participant_country_code can weakly "
                  "link back to athletes.",
    })

    return report


def write_reports(validation: dict, stats: dict) -> None:
    """Write markdown reports into reports/."""
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # ---- data_processing_report.md ----
    lines = [
        "# Data Processing Report",
        "",
        f"Generated: {validation['generated_at']}",
        "",
        "## What was cleaned / transformed",
        "",
        "- **athletes.csv**: height/weight `0.0` -> missing; `birth_date` parsed "
        "to datetime; `age_years` derived vs 2024-07-26 (opening ceremony); "
        "`disciplines`/`events` parsed from stringified lists; ID columns -> string.",
        "- **medallists.csv / medals.csv**: codes -> string; dates parsed; "
        "`medal_code` -> nullable Int64. `is_medallist` flag left untouched.",
        "- **teams.csv / coaches.csv / nocs.csv**: codes -> string; coach "
        "birth_date parsed.",
        "- **schedules.csv**: 8 exact duplicate rows removed; start/end dates "
        "parsed (tz-aware UTC+02:00).",
        "- **schedules_preliminary.csv**: UTC dates parsed.",
        "- **venues.csv**: `sports` parsed from stringified list; dates parsed.",
        "- **results/*.csv**: concatenated into one table with `sport` column "
        "from filename; codes kept as strings.",
        "",
        "## What was excluded and why",
        "",
        "- No rows were dropped except exact schedule duplicates.",
        "- Sparse bio fields (ritual, hero, influence, ...) were kept as-is; "
        "they are not suitable as ML features but may enrich profiles.",
        "- Raw CSVs were never modified.",
        "",
        "## Per-table cleaning stats",
        "",
        "| table | stats |",
        "|---|---|",
    ]
    for name, st in stats.items():
        lines.append(f"| {name} | `{st}` |")
    lines += [
        "",
        "## Remaining data-quality limitations",
        "",
        "See `data_validation.md` warnings section for the full list. Key items:",
        "",
        "- `athletes.weight` ~97% missing; `height` ~54% missing.",
        "- `athletes.country` vs `nationality` differ in ~189 rows.",
        "- `medallists.is_medallist=False` rows still carry medal_type (team "
        "members) - semantics unresolved.",
        "- No continent, coordinates, or athlete photos in source data.",
        "- `schedules.venue` names don't perfectly match `venues.csv` names.",
        "",
        "## Dataset readiness",
        "",
        "**Ready for dashboard development:** athletes, medallists, medals, "
        "medals_total, nocs, events, schedules, venues, teams, coaches.",
        "",
        "**Suitable for future ML (Candidate A - medal prediction):** "
        "athletes + medallists (labels). Features: age, gender, NOC, "
        "sport/discipline, height (+missingness indicators).",
        "",
        "**Weak for ML:** results/*.csv (different ID system), weight column.",
    ]
    (config.REPORTS_DIR / "data_processing_report.md").write_text(
        "\n".join(lines), encoding="utf-8")

    # ---- data_validation.md ----
    vlines = [
        "# Data Validation Report",
        "",
        f"Generated: {validation['generated_at']}",
        "",
        "## Table summary",
        "",
        "| table | rows | cols | duplicates |",
        "|---|---|---|---|",
    ]
    for name, t in validation["tables"].items():
        if name == "_pk":
            continue
        vlines.append(f"| {name} | {t['rows']} | {t['cols']} | {t['duplicates']} |")

    vlines += ["", "## Primary-key uniqueness", "", "| key | rows | unique | is_unique |", "|---|---|---|---|"]
    for label, chk in validation["tables"].get("_pk", {}).items():
        vlines.append(f"| {label} | {chk['rows']} | {chk['unique']} | {chk['is_unique']} |")

    vlines += ["", "## Foreign-key / relationship checks", "",
               "| relationship | child_rows | matched | match_% | unmatched_examples |",
               "|---|---|---|---|---|"]
    for rel in validation["relationships"]:
        if "match_pct" in rel:
            vlines.append(
                f"| {rel['relationship']} | {rel.get('child_rows','')} | "
                f"{rel.get('matched', rel.get('matched_total',''))} | "
                f"{rel.get('match_pct','')} | {rel.get('unmatched_examples', [])} |")
        else:
            vlines.append(
                f"| {rel['relationship']} | {rel.get('child_rows','')} | "
                f"{rel.get('matched_total','')} | {rel.get('match_pct','')} | "
                f"{rel.get('unmatched_examples', [])} |")

    vlines += ["", "## Warnings & unresolved issues", ""]
    for w in validation["warnings"]:
        vlines.append(f"### {w['check']}")
        vlines.append("")
        vlines.append(w["detail"])
        if "affected_events" in w:
            vlines.append("")
            vlines.append(f"Affected events: {w['affected_events']}")
        vlines.append("")

    # Missing-value appendix (>1%)
    vlines += ["## Missing values >= 1%", ""]
    for name, t in validation["tables"].items():
        if name == "_pk" or not t["missing_pct_ge_1"]:
            continue
        vlines.append(f"### {name}")
        for col, pct in t["missing_pct_ge_1"].items():
            vlines.append(f"- `{col}`: {pct}%")
        vlines.append("")

    (config.REPORTS_DIR / "data_validation.md").write_text(
        "\n".join(vlines), encoding="utf-8")


def main() -> None:
    print("=" * 60)
    print("Paris 2024 Olympic - Data Pipeline")
    print("=" * 60)
    result = run_pipeline()
    data, stats = result["data"], result["stats"]

    print("\nRunning validation...")
    validation = validate(data)
    write_reports(validation, stats)

    print(f"\nProcessed data -> {config.PROCESSED_DIR}")
    print(f"Reports        -> {config.REPORTS_DIR}")
    print("\nWarnings:")
    for w in validation["warnings"]:
        print(f"  - {w['check']}: {w['detail'][:120]}")
    print("\nDone.")


if __name__ == "__main__":
    main()
