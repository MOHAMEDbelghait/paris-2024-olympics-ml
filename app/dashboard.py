"""Gradio dashboard: global filters + Overview & KPIs tab.

Remaining tabs are honest placeholders for later development stages.
"""
import logging
import time

import gradio as gr
import pandas as pd

from . import charts, data, experiments, monitoring, regmodel
from . import models as ml_models

log = logging.getLogger(__name__)


def _kpi_cards(items):
    """items: list of (label, value, sub)."""
    cards = "".join(
        f'<div class="kpi"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-sub">{sub}</div></div>'
        for label, value, sub in items
    )
    return f'<div class="kpi-grid">{cards}</div>'


def _overview(countries, sports, medal_types):
    """Compute all Overview outputs for the current filter selection."""
    ath = data.athletes()
    am = data.athlete_mask(countries, sports, medal_types)
    ath_f = ath[am]

    med = data.medallists()
    mlm = data.medallists_mask(countries, sports, medal_types)
    med_f = med[mlm]

    aw = data.medals()
    mw = data.medals_mask(countries, sports, medal_types)
    aw_f = aw[mw]

    ev = data.events()
    ev_f = ev[data.events_mask(sports)]
    n_events = ev_f[["sport", "event"]].drop_duplicates().shape[0]

    # --- KPIs ---
    n_athletes = len(ath_f)
    n_nocs = ath_f["country_code"].nunique()
    n_sports = len({s for S in ath_f["sports"] for s in S}) if n_athletes else 0
    n_medal_records = len(med_f)  # athlete-level rows in medallists.csv
    kpi_html = _kpi_cards([
        ("Total athletes", f"{n_athletes:,}", "unique athlete profiles"),
        ("Countries / NOCs", f"{n_nocs:,}", "with selected athletes"),
        ("Sports", f"{n_sports:,}", "discipline labels"),
        ("Medal records", f"{n_medal_records:,}", "athlete-level medal records"),
        ("Events", f"{n_events:,}", "distinct (sport, event) pairs"),
    ])

    # --- Donut: award-level medals.csv (avoids counting team members individually) ---
    counts = {"Gold": 0, "Silver": 0, "Bronze": 0}
    if len(aw_f):
        vc = aw_f["medal_type"].value_counts()
        for full, short in data.MEDAL_SHORT.items():
            counts[short] = int(vc.get(full, 0))
    donut = charts.medal_donut(counts) if sum(counts.values()) else \
        charts.empty_notice_figure("No medal records match the filters")

    # --- Top-10 standings: official medals_total (NOC-level, no double counting) ---
    mt = data.medals_total()
    if data._nonempty(countries):
        mt = mt[mt["country_code"].isin(countries)]
    # sport filter cannot be applied to medals_total (no sport column) - documented
    medal_cols = [data.MEDAL_SHORT_INV[t] for t in (medal_types or [])]
    bar = charts.top10_standings(mt, medal_cols) if len(mt) else \
        charts.empty_notice_figure("No standings match the filters")

    notes = []
    if data._nonempty(sports):
        notes.append("Sport filter applies to athlete/medal/event counts; it cannot be applied to the official standings table (no sport column) — standings reflect selected countries only.")
    if not data._nonempty(medal_types):
        notes.append("Standings are ranked by total medals; select a medal type to rank by that medal only.")
    note_md = "  \n".join(f"> {n}" for n in notes) if notes else ""

    return kpi_html, donut, bar, note_md


def _global(countries, sports, medal_types):
    """Global & Continental tab: map + hierarchy + grouped bars.
    All three charts use award-level medals joined to the geo reference."""
    g = data.continent_awards(countries, sports, medal_types)

    if len(g) == 0:
        empty = charts.empty_notice_figure("No medal awards match the filters")
        return empty, empty, empty, "> No medal awards match the current filters."

    map_fig = charts.world_choropleth(g)
    tree_fig = charts.continent_treemap(g)
    bar_fig = charts.continent_medal_bars(g)

    notes = []
    unmapped = data.unmapped_polygons(g)
    if unmapped:
        parts = ", ".join(f"{u['country_code']} ({u['country_long']}, {u['awards']} awards)"
                          for u in unmapped)
        notes.append(f"The world map cannot draw polygons for non-geographic entries: "
                     f"{parts}. Their awards remain in the continental totals below.")
    unmapped_total = int(sum(u["awards"] for u in unmapped))
    notes.append(f"All {len(g):,} medal awards are classified by continent "
                 f"({unmapped_total} without a country polygon). Counts are "
                 f"award-level records — one per medal awarded, not per athlete.")
    note_md = "  \n".join(f"> {n}" for n in notes)
    return map_fig, tree_fig, bar_fig, note_md


# ------------------------------------------------- Task 11.3: athlete profiles

def _initials(name):
    parts = [p for p in str(name).replace("-", " ").split() if p]
    return "".join(p[0] for p in parts[:2]).upper() or "?"


def _profile_html(profile):
    """Render one athlete profile card as HTML."""
    if profile is None:
        return ('<div class="ath-card"><div class="ath-empty">'
                "Select an athlete to view their profile.</div></div>")
    p = profile
    def val(v, fmt=str, missing="Not available in source data"):
        if v is None or (isinstance(v, float) and pd.isna(v)) or v == "":
            return f'<span class="ath-missing">{missing}</span>'
        return fmt(v)
    height = val(p["height_cm"], lambda v: f"{v:.0f} cm")
    weight = val(p["weight_kg"], lambda v: f"{v:.0f} kg")
    age = val(p["age_years"], lambda v: f"{v:.1f} years")
    disciplines = ", ".join(p["disciplines"]) if p["disciplines"] else \
        '<span class="ath-missing">Not available in source data</span>'
    coach = p["coach_text"] or \
        '<span class="ath-missing">Coach information unavailable</span>'
    if p["is_medallist"]:
        types = ", ".join(p["medal_types"]) if p["medal_types"] else "medal"
        medal_html = (f'<span class="ath-badge medalist">Medalist</span> '
                      f'<span class="ath-sub">{types}</span>')
        if p["team_squad_only"]:
            medal_html += ('<div class="ath-sub">Counted as a medalist through '
                           'membership in a medal-winning team.</div>')
    else:
        medal_html = '<span class="ath-badge">No medal record</span>'
    return f"""
    <div class="ath-card">
      <div class="ath-head">
        <div class="ath-avatar">{_initials(p['name'])}</div>
        <div>
          <div class="ath-name">{p['name']}</div>
          <div class="ath-sub">{p['country_long']} &middot; {p['gender'] or 'Unknown'}
            &middot; NOC {p['country_code']}</div>
          <div class="ath-photo-note">No official photo available — initials avatar shown.</div>
        </div>
      </div>
      <table class="ath-table">
        <tr><td>Sport / disciplines</td><td>{disciplines}</td></tr>
        <tr><td>Height</td><td>{height}</td></tr>
        <tr><td>Weight</td><td>{weight}</td></tr>
        <tr><td>Age at Paris 2024</td><td>{age} <span class="ath-sub">(born {val(p['birth_date'])})</span></td></tr>
        <tr><td>Medal status</td><td>{medal_html}</td></tr>
        <tr><td>Coach</td><td>{coach}</td></tr>
      </table>
    </div>"""


def _athlete_stats(countries, sports, medal_types):
    """Age/gender charts over the filtered athlete pool."""
    f = data.athlete_stats_frame(countries, sports, medal_types)
    violin = charts.age_violin(f)
    box = charts.age_box(f)
    rows, total = data.gender_distribution(countries, sports, medal_types)
    gbar = charts.gender_bar(rows, total)
    n_valid = int(f["age_years"].notna().sum())
    notes = [f"Population: {len(f):,} athletes matching the global filters; "
             f"{n_valid:,} have a valid birth date (age at {data.OLYMPIC_REF_DATE})."]
    if data._nonempty(medal_types):
        notes.append("Medal-type filter restricts this population to athletes with "
                     "matching medallists records (same rule as the Overview KPIs).")
    age_min, age_max = (f["age_years"].min(), f["age_years"].max()) \
        if n_valid else (None, None)
    if n_valid:
        notes.append(f"Age range {age_min:.1f}–{age_max:.1f} years; extreme values "
                     "(e.g. teen gymnasts, veteran equestrians) are real source data, "
                     "not errors, and are preserved.")
    note_md = "  \n".join(f"> {n}" for n in notes)
    return violin, box, gbar, note_md


def _do_search(query, countries, sports, medal_types):
    """Search button / Enter: refresh match dropdown + count note."""
    hits, total = data.search_athletes(query, countries, sports, medal_types)
    choices = [(f"{r.name} — {r.country_long or r.country_code} [{r.code}]", r.code)
               for r in hits.itertuples()]
    if not str(query or "").strip():
        note = "Type part of an athlete's name to search (case-insensitive)."
    elif total == 0:
        note = "No athletes match this search within the current filters."
    elif total > len(hits):
        note = (f"{total:,} matches — showing the first {len(hits)}. "
                "Refine the search to narrow results.")
    else:
        note = f"{total:,} match{'es' if total != 1 else ''}."
    return gr.update(choices=choices, value=None), note


def _show_profile(code):
    if not code:
        return _profile_html(None)
    return _profile_html(data.athlete_profile(code))


def _athlete_refresh(query, selected, countries, sports, medal_types):
    """On global-filter change: refresh search matches, keep the selection
    only if that athlete is still eligible, re-render stats + profile."""
    choices_out, note = _do_search(query, countries, sports, medal_types)
    new_choices = choices_out["choices"]
    pool_codes = set(data.athlete_pool(countries, sports, medal_types)["code"])
    pool_ok = bool(selected) and selected in pool_codes
    violin, box, gbar, age_note = _athlete_stats(countries, sports, medal_types)
    profile_html = _profile_html(data.athlete_profile(selected)) if pool_ok else \
        _profile_html(None)
    dd_update = gr.update(choices=new_choices, value=selected if pool_ok else None)
    return violin, box, gbar, age_note, dd_update, profile_html, note


# ------------------------------------------------- Task 11.4: arena & schedule

def _schedule(sports, date_from, date_to, status, venue):
    """Competition Arena & Schedule outputs. Only the global SPORT filter and
    the local date/status/venue filters apply - sessions have no nation or
    medal attribution, so country/medal filters are intentionally ignored."""
    df = data.schedule_sessions(sports, date_from, date_to, status, venue)
    df = df.copy()
    df["venue_c"] = df["venue"].map(data.schedule_canonical_venue)

    timeline = charts.daily_timeline(df)
    gantt = charts.session_gantt(df)
    counts = data.venue_session_counts(df)
    vmap = charts.venue_map(data.venues(), counts)

    table = df[["day", "start_date", "end_date", "discipline", "event",
                "phase", "gender", "venue_c", "status"]].rename(columns={
        "day": "Date", "start_date": "Start", "end_date": "End",
        "discipline": "Sport", "event": "Event", "phase": "Phase",
        "gender": "Gender", "venue_c": "Venue", "status": "Status"})
    n_total = len(table)
    table = table.head(500)

    notes = [
        "> Country/NOC and medal-type filters do **not** apply here: schedule "
        "sessions are competition sessions, not attributed to nations or medals.",
        "> Sessions are **not** unique Olympic events — heats, semis and finals "
        "of one event are separate rows (329 distinct events at Paris 2024).",
        f"> Showing {min(n_total, 500):,} of {n_total:,} sessions"
        + (" (table capped at 500 rows)." if n_total > 500 else "."),
    ]
    vc = df["status"].value_counts()
    extras = [f"{k}: {int(v):,}" for k, v in vc.items() if k != "FINISHED"]
    if extras:
        notes.append("> Non-finished sessions — " + "; ".join(extras) + ".")
    unmapped = int(df["venue_c"].isna().sum())
    if unmapped:
        notes.append(f"> {unmapped:,} sessions have no venue (Opening/Closing "
                     "ceremonies) and appear as 'Ceremony / no venue' in the Gantt.")
    note_md = "  \n".join(notes)
    return timeline, gantt, vmap, table, note_md


def _update_all(countries, sports, medal_types, query, selected,
                date_from, date_to, status, venue):
    """Single handler for every filter change: Overview + Global &
    Continental + Athlete Profiles + Competition Arena & Schedule."""
    return (_overview(countries, sports, medal_types) +
            _global(countries, sports, medal_types) +
            _athlete_refresh(query, selected, countries, sports, medal_types) +
            _schedule(sports, date_from, date_to, status, venue))


# ------------------------------------------------- Task 11.5: machine learning

def _ml_predict_core(model_key, age, height, gender, country, discipline,
                     function, n_events):
    """Returns (result_html, result_dict|None). result_dict is None for
    invalid input; otherwise it carries probability/predicted/threshold and
    the measured inference latency in milliseconds."""
    spec = ml_models.MODELS[model_key]
    if spec["uses_country"] and not country:
        return ('<div class="ath-card"><div class="ath-empty">'
                "<b>Invalid input:</b> Model A requires a Country/NOC "
                "selection.</div></div>"), None
    feats, err = ml_models.build_features(age, height, gender, country,
                                          discipline, function, n_events)
    if err:
        return (f'<div class="ath-card"><div class="ath-empty">'
                f"<b>Invalid input:</b> {err}</div></div>"), None
    t0 = time.perf_counter()
    r = ml_models.predict(model_key, feats)
    r["latency_ms"] = (time.perf_counter() - t0) * 1000
    verdict = "Medalist" if r["predicted"] else "Non-medalist"
    cmp_txt = ("at or above" if r["probability"] >= r["threshold"]
               else "below")
    country_note = ("Uses your selected NOC as a feature."
                    if r["uses_country"] else
                    "This model excludes country/NOC by design.")
    html = f"""
    <div class="ath-card">
      <div class="ath-head">
        <div class="ath-name">{r['model_label']}</div>
      </div>
      <table class="ath-table">
        <tr><td>Predicted class</td><td><span class="ath-badge {'medalist' if r['predicted'] else ''}">{verdict}</span></td></tr>
        <tr><td>Estimated medalist probability</td><td><b>{r['probability']*100:.1f}%</b></td></tr>
        <tr><td>Decision threshold</td><td>{r['threshold']:.2f}</td></tr>
        <tr><td>Comparison</td><td>Probability is {cmp_txt} the threshold → predicted <b>{verdict.lower()}</b>.</td></tr>
      </table>
      <div class="ath-sub" style="margin-top:8px">
        {country_note} Probability is an estimate in the <b>Paris 2024 training
        context</b> — not a guaranteed chance of winning a medal, and not a
        calibrated confidence score.
      </div>
      <div class="ath-missing" style="margin-top:6px">
        An athlete is considered a medalist when recorded as a medal recipient
        at Paris 2024, including members of medal-winning teams.
      </div>
      <div class="ath-missing" style="margin-top:6px">
        Limitation: this model was trained using Paris 2024 athlete data. It
        demonstrates classification on patterns from this dataset; it is not a
        validated predictor of medal outcomes in future Olympic editions.
      </div>
    </div>"""
    return html, r


def _ml_predict(model_key, age, height, gender, country, discipline,
                function, n_events):
    """Backward-compatible wrapper: returns only the result HTML."""
    return _ml_predict_core(model_key, age, height, gender, country,
                            discipline, function, n_events)[0]


def _ml_predict_ui(model_key, age, height, gender, country, discipline,
                   function, n_events):
    """Prediction + optional anonymous W&B monitoring + feedback summary."""
    html, r = _ml_predict_core(model_key, age, height, gender, country,
                               discipline, function, n_events)
    if r is not None:
        monitoring.log_prediction(
            model_key, r["probability"], r["predicted"], r["threshold"],
            r["latency_ms"], age, height, gender, country, discipline,
            function)
    pos, neg, n = monitoring.feedback_summary()
    fb = (f"Session feedback: {pos} positive / {neg} negative "
          f"({n} response{'s' if n != 1 else ''}).") if n else \
         "Optional feedback on the latest prediction appears after you predict."
    return html, monitoring.status(), fb


def _ml_feedback(value):
    ok = monitoring.submit_feedback(value)
    pos, neg, n = monitoring.feedback_summary()
    if not ok:
        return "No prediction logged yet — run Predict first."
    return (f"Feedback recorded ({'positive' if value == 1 else 'negative'}). "
            f"Session totals: {pos} positive / {neg} negative.")


def _ml_importance(model_key):
    names, values, subtitle = ml_models.importance(model_key)
    return charts.feature_relevance(names, values, subtitle)


def _ml_model_change(model_key):
    spec = ml_models.MODELS[model_key]
    return (gr.update(visible=spec["uses_country"]),
            _ml_importance(model_key))


def _eval_markdown():
    meta = ml_models.metadata()
    ma, mb = meta["models"]["model_a_known_country"], meta["models"]["model_b_unseen_country"]
    ga, gb = meta["groupkfold_context"]["ModelA_RF_known_country"], \
        meta["groupkfold_context"]["ModelB_LogReg_unseen_country"]
    def row(m, g, name):
        t = m["test_metrics"]
        return (f"| {name} | {t['precision']:.3f} | {t['recall']:.3f} | "
                f"{t['f1']:.3f} | {t['roc_auc']:.3f} | {t['pr_auc']:.3f} | "
                f"{g['pr_auc_mean']:.3f} ± {g['pr_auc_std']:.3f} |")
    return f"""
### Verified evaluation metrics

Held-out random test split (stratified 80/20, random_state=42) vs stricter
**NOC-grouped** cross-validation (athletes of the same country never split
across folds):

| Model | Precision | Recall | F1 | ROC-AUC | PR-AUC (random) | PR-AUC (NOC-grouped) |
|---|---|---|---|---|---|---|
{row(ma, ga, 'A — RandomForest + country_code')}
{row(mb, gb, 'B — LogisticRegression, no country')}

> Only **18.5%** of athletes won a medal, so accuracy is misleading — PR-AUC
> and F1 are the meaningful metrics. The large gap between random-split and
> NOC-grouped PR-AUC shows Model A memorizes countries seen in training;
> Model B generalizes better to unseen NOCs but is weaker overall. Neither
> model has been validated on a future Olympic edition.

> Experiments, sweeps and versioned model/dataset artifacts are logged in
> [W&B](https://forge.coreweave.com/wandb/belghaitmohamed1-ooooooooooozyy/paris-2024-olympics-ml)
> (`paris-2024-olympics-ml` project); both models are registered in its Model
> Registry. No user-entered data is sent to W&B.

> **Scope:** this tab demonstrates **three experiments** — athlete medalist
> classification (this section), athlete profile clustering and country medal
> regression (sibling sections).
"""


# ------------------------------------------------- Task 12.3: saved experiments

_CLUSTER_NAMES = {
    0: "younger, smaller-stature, female-dominated",
    1: "younger, taller, male-dominated",
    2: "older, tallest, mixed gender",
}

_REG_FEATURES = ["n_athletes (delegation size)", "n_female", "n_male",
                 "pct_female", "mean_age", "n_disciplines", "n_events"]


def _exp_error(component, what):
    """Graceful unavailable-state when an analysis artifact is missing."""
    return (f"> **{what} is temporarily unavailable.** "
            f"Please try again later.")


def _cluster_overview_md():
    try:
        m = experiments.cluster_metrics()
        n = int(str(m["approach"]).split("n=")[1].rstrip(")").replace(",", ""))
        sil = m["kmeans_silhouette"]
        pca = sum(m["pca_explained_variance"]) * 100
        k = m["k_selected"]
        sizes = m["cluster_sizes"]
        return f"""
**Athlete Profile Clustering**

*Explore three athlete groups identified through demographic and physical
characteristics.*

> Research question: *can athletes be grouped into meaningful profiles from
> physical and demographic characteristics alone?*

- Approach: **age + height + gender** (one-hot), StandardScaler pipeline
- Athletes used: **{n:,}** complete age+height cases — only **~45.7%** of the
  11,113-athlete dataset; the rest were excluded because height is missing
- Algorithm: **K-Means**, K={k}, `random_state=42`
- Silhouette score: **{sil:.3f}** (K=2 scored 0.341 but produced a near-degenerate
  gender split; K=3 was chosen for interpretability — see silhouette chart)
- PCA explained variance (2D visualisation only): **{pca:.1f}%**
- Cluster sizes: """ + ", ".join(f"C{i}={int(s)}" for i, s in sorted(sizes.items(), key=lambda kv: int(kv[0]))) + """

> These are precomputed analysis results, not a live re-clustering.
> Global dashboard filters do not apply to this section.
"""
    except Exception:
        return _exp_error("markdown", "Clustering overview")


def _cluster_profile_html(cluster_id):
    """Profile card for one saved cluster (descriptive medal % only)."""
    try:
        p = experiments.cluster_profiles()
        row = p[p["cluster"] == int(cluster_id)]
        if row.empty:
            return '<div class="ath-card"><div class="ath-empty">Unknown cluster.</div></div>'
        r = row.iloc[0]
        cid = int(r["cluster"])
        name = _CLUSTER_NAMES.get(cid, "")
        return f"""
    <div class="ath-card">
      <div class="ath-head"><div class="ath-name">Cluster {cid} — {name}</div></div>
      <table class="ath-table">
        <tr><td>Athletes</td><td><b>{int(r['n']):,}</b> ({int(r['n'])/5078*100:.1f}% of clustered sample)</td></tr>
        <tr><td>Mean age</td><td>{r['mean_age']:.1f} years</td></tr>
        <tr><td>Mean height</td><td>{r['mean_height']:.1f} cm</td></tr>
        <tr><td>Gender</td><td>{r['pct_female']:.1f}% female / {100-r['pct_female']:.1f}% male</td></tr>
        <tr><td>Medalist share</td><td>{r['medal_pct']:.1f}% <span class="ath-sub">(post-hoc descriptive only — medals were never used to build the clusters)</span></td></tr>
        <tr><td>Top disciplines</td><td>{r['top_disciplines']}</td></tr>
      </table>
    </div>"""
    except Exception:
        return ('<div class="ath-card"><div class="ath-empty">'
                "Athlete profile information is temporarily unavailable. "
                "Please try again later.</div></div>")


def _cluster_sizes_fig():
    try:
        m = experiments.cluster_metrics()
        return charts.cluster_sizes_chart(m["cluster_sizes"])
    except Exception:
        return charts.empty_notice_figure("Cluster metrics unavailable")


def _cluster_static_figures():
    """(profile_chart, silhouette_chart) built once from saved artifacts."""
    try:
        p = experiments.cluster_profiles()
        m = experiments.cluster_metrics()
        prof_fig = charts.cluster_profile_chart(p)
        sil_fig = charts.silhouette_chart(m["scan_b"], m.get("agglo_b"))
        return prof_fig, sil_fig, None
    except Exception:
        empty = charts.empty_notice_figure("Clustering analysis is temporarily unavailable")
        return empty, empty, _exp_error("figures", "Cluster charts")


def _reg_overview_md():
    try:
        m = experiments.regression_metrics()
        cv = experiments.regression_cv()
        # population facts verified in notebook 08
        return f"""
**Country Medal Regression**

*Explore how national delegation characteristics are associated with medal
totals across participating Olympic delegations.*

> Research question: *how well can delegation characteristics explain Paris
> 2024 country medal totals?*

- Universe: **206 participating NOCs** — **92** with medals (official standings,
  values preserved) + **114** verified zero-medal participants (`Total = 0`)
- Target: official `Total` medals; **Σ Total = 1,043** (unchanged by the join)
- Features: delegation size (`n_athletes`), gender counts/share
  (`n_female`, `n_male`, `pct_female`), `mean_age`, and program breadth
  (`n_disciplines`, `n_events`)
- Split: 80/20 (`random_state=42`) → 164 train / 42 test; 5-fold CV on train
- Models: DummyRegressor, Linear Regression, Random Forest, RF on `log1p(Total)`

> These are precomputed analysis results — no model is retrained here, and
> global dashboard filters do not apply to this section.
"""
    except Exception:
        return _exp_error("markdown", "Regression overview")


def _reg_metrics_frame():
    """Test-set metrics table from saved JSON (original medal scale)."""
    try:
        m = experiments.regression_metrics()
        cv = experiments.regression_cv()
        rows = []
        for model in m["R2"]:
            rows.append({
                "Model": model,
                "MAE": round(m["MAE"][model], 3),
                "RMSE": round(m["RMSE"][model], 3),
                "R² (test)": round(m["R2"][model], 3),
                "CV R² (pooled out-of-fold, original scale)":
                    round(cv[model]["mean"], 3),
            })
        return pd.DataFrame(rows)
    except Exception:
        return pd.DataFrame()


def _reg_cv_markdown():
    try:
        cv = experiments.regression_cv()
        lines = ["> **Cross-validation detail:** values above are *pooled "
                 "out-of-fold* R² on the **original medal-count scale** "
                 "(the log-target model's predictions are back-transformed "
                 "with `expm1` before scoring — no transformed-scale metric "
                 "is mixed in). Per-fold R² varied widely during "
                 "cross-validation "
                 "(e.g. one Linear fold ≈ −2.8), so treat CV as indicative."]
        return "  \n".join(lines)
    except Exception:
        return _exp_error("markdown", "Cross-validation details")


def _reg_coef_frame():
    try:
        c = experiments.regression_coefficients()
        c.columns = ["feature", "standardised_coef"]
        return c.round(3)
    except Exception:
        return pd.DataFrame()


def _reg_static_figures():
    """(compare_chart, importance_chart) from saved artifacts."""
    try:
        m = experiments.regression_metrics()
        fi = experiments.regression_importance()
        return (charts.regression_compare_chart(m),
                charts.regression_importance_chart(fi), None)
    except Exception:
        empty = charts.empty_notice_figure("Regression analysis is temporarily unavailable")
        return empty, empty, _exp_error("figures", "Regression charts")


def _reg_plots(model):
    try:
        p = experiments.regression_predictions()
        return (charts.regression_pred_chart(p, model),
                charts.regression_resid_chart(p, model))
    except Exception:
        empty = charts.empty_notice_figure("Prediction charts are temporarily unavailable")
        return empty, empty


def _reg_predict(noc, variant):
    """Interactive medal-total estimate for one NOC (Task 13.16.5).

    Returns (result_html, features_dataframe). Real model inference via
    app.regmodel — no simulation. Independent of global dashboard filters.
    """
    empty = pd.DataFrame()
    try:
        r = regmodel.predict(noc, variant)
    except ValueError as e:
        # Intentional validation messages only (unknown NOC, insufficient
        # delegation data) — safe, fixed strings defined in app.regmodel.
        return (f'<div class="ath-card"><div class="ath-empty">'
                f"{e}</div></div>"), empty
    except Exception:
        # Never leak internals (paths, tracebacks) into the UI.
        log.exception("regression inference failed (noc=%r variant=%r)",
                      noc, variant)
        return ('<div class="ath-card"><div class="ath-empty">'
                "Unable to produce an estimate right now. "
                "Please try again later.</div></div>"), empty

    feat_rows = [{"feature": k,
                  "value": (round(v, 3) if isinstance(v, float) else v)}
                 for k, v in r["features"].items()]
    part_txt = ("held-out test NOC — genuinely out-of-sample estimate"
                if r["partition"] == "held-out test"
                else "training NOC — in-sample estimate, not independent validation")
    neg_note = (
        f"<br><b>Transparency note:</b> the model's raw output was "
        f"<b>{r['raw_estimate']:.2f}</b> (negative). Medal counts cannot be "
        f"negative, so the estimate shown is clamped at 0 — the raw value is "
        f"reported here rather than hidden."
        if r["negative_raw"] else "")
    diff = r["difference"]
    diff_txt = f"{diff:+.1f}" if diff >= 0 else f"{diff:.1f}"
    html = f"""
<div class="ath-card">
  <div class="ath-head">
    <div class="ath-avatar">{r['noc'][:2]}</div>
    <div>
      <div class="ath-name">{r['country']}</div>
      <div class="ath-sub">{r['variant_label']} · {part_txt}</div>
    </div>
  </div>
  <table class="ath-table">
    <tr><td>Estimated Paris 2024 medal total</td>
        <td><b>{r['estimate']:.1f}</b> medals</td></tr>
    <tr><td>Official Paris 2024 result</td>
        <td><b>{int(r['actual_total'])}</b> medals</td></tr>
    <tr><td>Estimate − actual</td><td>{diff_txt} medals</td></tr>
    <tr><td>Model test R² / CV R²</td>
        <td>{r['test_r2']:.3f} / {r['cv_r2']:.3f}</td></tr>
  </table>
  <div class="ath-sub" style="margin-top:8px">
    This is a model <b>estimate</b> for Paris 2024 from observed Paris 2024
    delegation characteristics — <b>not a forecast</b> for future Olympics.
    {"The log1p variant scored better on the original test split but worse under "
      "cross-validation — both are shown honestly." if r['variant'] == 'log1p' else
      "Association model on a single Games edition; feature importance is not causation."}
    {neg_note}
  </div>
</div>"""
    return html, pd.DataFrame(feat_rows)


def _reg_limitations_md():
    return """
> **Limitation:** this experiment explains associations *within* the Paris 2024
> dataset. Features and medal outcomes come from the same Olympic edition; the
> model has **not** been validated as a predictor of medal totals in future
> Olympic Games. Only 206 country-level observations; aggregation hides
> individual athletes; totals are zero-inflated and skewed; CV varies widely
> between folds; feature importance indicates association, not causation
> (delegation size, event participation and gender counts are correlated).
"""


def _clear(countries_dd, sports_dd, medals_dd, query_tb,
           date_from, date_to, status_dd, venue_dd):
    return ([], [], [], "",
            "2024-07-24", "2024-08-11", "All", "All venues",
            *_overview([], [], []), *_global([], [], []),
            *_athlete_stats([], [], []),
            gr.update(choices=[], value=None), _profile_html(None),
            "Type part of an athlete's name to search (case-insensitive).",
            *_schedule([], "2024-07-24", "2024-08-11", "All", "All venues"))


def build_dashboard():
    countries, sports = data.filter_options()
    country_choices = countries  # list of (label, code)
    ml_opts = ml_models.category_options()

    # Task 12.3: saved clustering + regression artifacts (computed once)
    cluster_prof_fig, cluster_sil_fig, cluster_err = _cluster_static_figures()
    reg_compare_fig, reg_imp_fig, reg_err = _reg_static_figures()
    reg_pred_fig0, reg_resid_fig0 = _reg_plots("Random Forest")
    cluster_dd_choices = [(f"Cluster {i} — {_CLUSTER_NAMES.get(i, '')}", i)
                          for i in (0, 1, 2)]
    reg_model_choices = [("Dummy (mean)", "Dummy (mean)"),
                         ("Linear Regression", "Linear Regression"),
                         ("Random Forest", "Random Forest"),
                         ("RF (log1p target)", "RF (log1p target)")]
    # Task 13.16.5: interactive inference options (all 206 participating NOCs)
    reg_noc_opts = regmodel.country_options()
    reg_variant_choices = [(v["label"], k) for k, v in regmodel.VARIANTS.items()]

    css = """
    .kpi-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin: 12px 0 20px; }
    .kpi { background: #fff; border: 1px solid #d1d5db; border-radius: 10px;
           padding: 14px 16px; box-shadow: 0 1px 2px rgba(0,0,0,.04); }
    .kpi-label { font-size: 12px; color: #6b7280; text-transform: uppercase; letter-spacing: .04em; }
    .kpi-value { font-size: 26px; font-weight: 700; color: #111827; margin: 4px 0; }
    .kpi-sub { font-size: 11px; color: #6b7280; }
    .ath-card { background:#fff; border:1px solid #d1d5db; border-radius:10px;
                padding:16px 20px; margin:8px 0; color:#111827; }
    .ath-head { display:flex; gap:14px; align-items:center; margin-bottom:10px; }
    .ath-avatar { width:52px; height:52px; border-radius:50%; background:#4C78A8;
                  color:#fff; font-size:20px; font-weight:700; display:flex;
                  align-items:center; justify-content:center; flex-shrink:0; }
    .ath-name { font-size:18px; font-weight:700; color:#111827; }
    .ath-sub { font-size:12px; color:#374151; }
    .ath-photo-note { font-size:11px; color:#4b5563; font-style:italic; }
    .ath-table { width:100%; border-collapse:collapse; font-size:13px; }
    .ath-table td { padding:5px 8px; border-top:1px solid #e5e7eb;
                    vertical-align:top; color:#111827; }
    .ath-table td:first-child { color:#4b5563; width:170px; }
    .ath-missing { color:#4b5563; font-style:italic; }
    .ath-badge { display:inline-block; padding:2px 10px; border-radius:999px;
                 font-size:12px; font-weight:600; background:#e5e7eb; color:#374151; }
    .ath-badge.medalist { background:#fef3c7; color:#92400e; }
    .ath-empty { color:#4b5563; font-style:italic; padding:12px 0; }
    """

    with gr.Blocks(title="Paris 2024 Olympics — Analytics & ML Dashboard") as demo:
        gr.Markdown("# Paris 2024 Olympic Games — Analytics & ML Dashboard\n"
                    "Interactive exploration of athletes, medals, venues and "
                    "machine-learning analyses from the Paris 2024 Games.")

        # ---------------- global filters ----------------
        gr.Markdown("### Global filters")
        with gr.Row():
            country_dd = gr.Dropdown(
                choices=country_choices, multiselect=True,
                label="Country / NOC", info="Empty = all countries", scale=3)
            sport_dd = gr.Dropdown(
                choices=sports, multiselect=True,
                label="Sport", info="Empty = all sports", scale=2)
            medal_dd = gr.CheckboxGroup(
                choices=["Gold", "Silver", "Bronze"],
                label="Medal type",
                info="None checked = all medal types")
            clear_btn = gr.Button("Clear filters", variant="secondary", scale=1)

        kpi_html = gr.HTML()
        filter_note = gr.Markdown(visible=True)

        tabs = gr.Tabs()
        with tabs:
            with gr.Tab("Overview & KPIs"):
                with gr.Row():
                    donut_plot = gr.Plot(label="Medal distribution")
                    bar_plot = gr.Plot(label="Top 10 standings")
            with gr.Tab("Global & Continental"):
                world_map = gr.Plot(label="World medal map")
                with gr.Row():
                    tree_plot = gr.Plot(label="Continent → Country → Sport → Medal", scale=1)
                    cont_bar = gr.Plot(label="Continents × medal type", scale=1)
                geo_note = gr.Markdown()
            with gr.Tab("Athlete Profiles"):
                gr.Markdown("Search the **filtered athlete population** (11,113 "
                            "profiles unfiltered). Selection is by unique athlete code.")
                with gr.Row():
                    query_tb = gr.Textbox(
                        label="Search by name", scale=3,
                        placeholder="e.g. 'simone', 'lebron', 'yuna' — partial, case-insensitive")
                    search_btn = gr.Button("Search", variant="primary", scale=1)
                athlete_dd = gr.Dropdown(
                    label="Matching athletes", multiselect=False, scale=4,
                    info="Shows up to 50 matches")
                search_note = gr.Markdown()
                profile_html = gr.HTML()
                gr.Markdown("### Age & gender analysis")
                with gr.Row():
                    age_violin = gr.Plot(label="Age violin", scale=1)
                    age_box = gr.Plot(label="Age box plot", scale=1)
                gender_plot = gr.Plot(label="Gender distribution")
                age_note = gr.Markdown()
            with gr.Tab("Competition Arena & Schedule"):
                gr.Markdown("Showing confirmed Paris 2024 competition sessions. "
                            "Preliminary schedules are excluded from this view. "
                            "The **Sport** filter applies to the schedule. "
                            "Country and Medal filters are not applicable because "
                            "competition sessions are not attributed to individual "
                            "countries or medal outcomes. Venue coordinates: "
                            "© OpenStreetMap contributors (ODbL) via Nominatim; "
                            "some venues from Wikipedia/Wikidata (CC BY-SA).")
                with gr.Row():
                    date_from = gr.DateTime(value="2024-07-24", include_time=False,
                                            type="string", label="From", scale=1)
                    date_to = gr.DateTime(value="2024-08-11", include_time=False,
                                          type="string", label="To", scale=1)
                    status_dd = gr.Dropdown(
                        ["All", "FINISHED", "CANCELLED", "SCHEDULED"], value="All",
                        label="Status", scale=1)
                    venue_dd = gr.Dropdown(
                        ["All venues"] + sorted(data.venue_coordinates().keys()),
                        value="All venues", label="Venue", scale=2)
                sched_note = gr.Markdown()
                sched_timeline = gr.Plot(label="Sessions per day")
                with gr.Row():
                    sched_gantt = gr.Plot(label="Session Gantt", scale=1)
                    sched_map = gr.Plot(label="Venue map", scale=1)
                sched_table = gr.Dataframe(
                    label="Schedule sessions", wrap=True, interactive=False)
            with gr.Tab("Machine Learning"):
                with gr.Tabs():
                    # ---------------- 1. Athlete Classification ----------------
                    with gr.Tab("Athlete Classification"):
                        gr.Markdown("Two trained **classification** models predict whether "
                                    "an athlete profile would have won a medal at Paris 2024. "
                                    "An athlete is considered a medalist when recorded as a "
                                    "medal recipient at Paris 2024, including members of "
                                    "medal-winning teams. Choose a model, fill the form, "
                                    "and submit.")
                        with gr.Row():
                            model_dd = gr.Dropdown(
                                choices=[("Model A — Random Forest (known-country)", "a"),
                                         ("Model B — Logistic Regression (country-independent)", "b")],
                                value="a", label="Model", scale=2)
                            ml_result = gr.HTML(scale=5)
                        with gr.Row():
                            ml_age = gr.Number(label="Age (years)", value=None, scale=1)
                            ml_height = gr.Number(label="Height (cm, optional)", value=None, scale=1)
                            ml_gender = gr.Dropdown(choices=ml_opts["gender"], value=None,
                                                    label="Gender", scale=1)
                            ml_country = gr.Dropdown(
                                choices=country_choices, value=None,
                                label="Country / NOC (Model A only)", scale=2,
                                info="Ignored by Model B")
                        with gr.Row():
                            ml_disc = gr.Dropdown(choices=sports, value=None,
                                                  label="Primary discipline", scale=2)
                            ml_func = gr.Dropdown(choices=ml_opts["function"], value=None,
                                                  label="Function", scale=1)
                            ml_nevents = gr.Number(label="Events entered (optional)",
                                                   value=None, scale=1)
                            predict_btn = gr.Button("Predict", variant="primary", scale=1)
                        ml_monitor_md = gr.Markdown(value=monitoring.status())
                        with gr.Row():
                            fb_pos_btn = gr.Button("Helpful", scale=1)
                            fb_neg_btn = gr.Button("Not helpful", scale=1)
                        fb_status_md = gr.Markdown(
                            value="Optional anonymous feedback on the latest "
                                  "prediction (no personal data collected).")
                        gr.Markdown("### Global feature relevance (not per-prediction)")
                        importance_plot = gr.Plot(label="Feature relevance")
                        gr.Markdown(_eval_markdown())

                    # ---------------- 2. Athlete Clustering ----------------
                    with gr.Tab("Athlete Clustering"):
                        gr.Markdown(_cluster_overview_md())
                        gr.Markdown("### Cluster visualisation")
                        pca_img = gr.Image(
                            value=experiments.cluster_figure("pca"),
                            label="PCA 2D projection of athlete clusters",
                            show_label=True, height=420)
                        gr.Markdown(
                            "> PCA reduces the original feature space to two dimensions "
                            "for visualisation. The displayed distances may not "
                            "represent all distances in the original feature space.")
                        if not experiments.cluster_figure("pca"):
                            gr.Markdown(_exp_error("image", "PCA figure"))
                        with gr.Row():
                            cluster_dd = gr.Dropdown(
                                choices=cluster_dd_choices, value=0,
                                label="Inspect a cluster", scale=1)
                            cluster_profile_html = gr.HTML(
                                value=_cluster_profile_html(0), scale=3)
                        gr.Markdown("### Cluster profiles")
                        cluster_prof_plot = gr.Plot(label="Cluster profile comparison",
                                                    value=cluster_prof_fig)
                        with gr.Row():
                            cluster_sizes_plot = gr.Plot(
                                label="Cluster sizes",
                                value=_cluster_sizes_fig(), scale=1)
                            cluster_sil_plot = gr.Plot(label="Silhouette by K",
                                                       value=cluster_sil_fig, scale=1)
                        if cluster_err:
                            gr.Markdown(cluster_err)
                        gr.Markdown("""
> **Limitations:** ~54% of athletes were excluded because height is
> unavailable, so the clustered sample may be biased; clusters largely reflect
> gender and physical stature; they are exploratory statistical groups, **not**
> official athlete categories; the medalist percentage is descriptive, not a
> causal finding.
""")

                    # ---------------- 3. Country Medal Regression ----------------
                    with gr.Tab("Country Medal Regression"):
                        gr.Markdown(_reg_overview_md())
                        gr.Markdown("### Try it — estimate a country's Paris 2024 medal total")
                        gr.Markdown(
                            "Select any participating NOC and run **real model "
                            "inference**: the seven delegation features are "
                            "computed from the actual athlete data, exactly as "
                            "in training. Independent of the global filters "
                            "above — this model uses its own country-level "
                            "population.")
                        with gr.Row():
                            reg_noc_dd = gr.Dropdown(
                                choices=reg_noc_opts, value=reg_noc_opts[0][1],
                                label="Country / NOC", scale=3)
                            reg_variant_dd = gr.Dropdown(
                                choices=reg_variant_choices, value="plain",
                                label="Model variant", scale=2)
                            reg_predict_btn = gr.Button(
                                "Predict medal count", variant="primary", scale=1)
                        reg_result_html = gr.HTML()
                        reg_feat_df = gr.Dataframe(
                            label="Delegation features used by the model",
                            interactive=False, wrap=True)
                        gr.Markdown("### Model comparison (test set, original medal scale)")
                        reg_metrics_df = gr.Dataframe(
                            value=_reg_metrics_frame(), label="Test + CV metrics",
                            interactive=False, wrap=True)
                        gr.Markdown(_reg_cv_markdown())
                        gr.Markdown("### Predictions & residuals (test-set results)")
                        reg_model_dd = gr.Dropdown(
                            choices=reg_model_choices, value="Random Forest",
                            label="Model", scale=2)
                        reg_pred_plot = gr.Plot(label="Actual vs predicted",
                                                value=reg_pred_fig0)
                        reg_resid_plot = gr.Plot(label="Residuals",
                                                 value=reg_resid_fig0)
                        with gr.Row():
                            reg_compare_plot = gr.Plot(
                                label="Metric comparison", value=reg_compare_fig,
                                scale=1)
                            reg_imp_plot = gr.Plot(
                                label="Feature importance", value=reg_imp_fig,
                                scale=1)
                        gr.Markdown("### Feature interpretation")
                        gr.Markdown(
                            "> Leading Random-Forest associations: **n_events** "
                            "(~0.26), **n_female** (~0.22), **n_athletes** (~0.19). "
                            "Delegation size, event participation and gender counts "
                            "are correlated variables — these are *associations*, "
                            "not independent causal effects.")
                        gr.Markdown("### Linear Regression coefficients (standardised)")
                        reg_coef_df = gr.Dataframe(
                            value=_reg_coef_frame(), label="Coefficients",
                            interactive=False, wrap=True)
                        gr.Markdown(_reg_limitations_md())
                        if reg_err:
                            gr.Markdown(reg_err)

        dash_outputs = [kpi_html, donut_plot, bar_plot, filter_note,
                        world_map, tree_plot, cont_bar, geo_note,
                        age_violin, age_box, gender_plot, age_note,
                        athlete_dd, profile_html, search_note,
                        sched_timeline, sched_gantt, sched_map, sched_table,
                        sched_note]
        filter_inputs = [country_dd, sport_dd, medal_dd, query_tb, athlete_dd,
                         date_from, date_to, status_dd, venue_dd]

        def update(*args):
            return _update_all(*args)

        for dd in (country_dd, sport_dd, medal_dd, date_from, date_to,
                   status_dd, venue_dd):
            dd.change(update, inputs=filter_inputs, outputs=dash_outputs)
        clear_btn.click(_clear,
                        inputs=[country_dd, sport_dd, medal_dd, query_tb,
                                date_from, date_to, status_dd, venue_dd],
                        outputs=[country_dd, sport_dd, medal_dd, query_tb,
                                 date_from, date_to, status_dd, venue_dd] +
                                dash_outputs)
        search_btn.click(_do_search,
                         inputs=[query_tb, country_dd, sport_dd, medal_dd],
                         outputs=[athlete_dd, search_note])
        query_tb.submit(_do_search,
                        inputs=[query_tb, country_dd, sport_dd, medal_dd],
                        outputs=[athlete_dd, search_note])
        athlete_dd.change(_show_profile, inputs=[athlete_dd],
                          outputs=[profile_html])
        model_dd.change(_ml_model_change, inputs=[model_dd],
                        outputs=[ml_country, importance_plot])
        predict_btn.click(_ml_predict_ui,
                          inputs=[model_dd, ml_age, ml_height, ml_gender,
                                  ml_country, ml_disc, ml_func, ml_nevents],
                          outputs=[ml_result, ml_monitor_md, fb_status_md])
        fb_pos_btn.click(lambda: _ml_feedback(1), outputs=[fb_status_md])
        fb_neg_btn.click(lambda: _ml_feedback(-1), outputs=[fb_status_md])
        cluster_dd.change(_cluster_profile_html, inputs=[cluster_dd],
                          outputs=[cluster_profile_html])
        reg_model_dd.change(_reg_plots, inputs=[reg_model_dd],
                            outputs=[reg_pred_plot, reg_resid_plot])
        reg_predict_btn.click(_reg_predict,
                              inputs=[reg_noc_dd, reg_variant_dd],
                              outputs=[reg_result_html, reg_feat_df])

        # initial render
        demo.load(update, inputs=filter_inputs, outputs=dash_outputs)
        demo.load(_ml_importance, inputs=[model_dd], outputs=[importance_plot])

    demo._dashboard_css = css
    return demo
