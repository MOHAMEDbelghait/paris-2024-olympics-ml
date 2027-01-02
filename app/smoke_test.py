"""Smoke test for the dashboard data layer (no Gradio server needed).

Run:  .venv/Scripts/python.exe -m app.smoke_test
"""
import re

import pandas as pd

from .dashboard import _overview, _global, _clear
from . import data


def athletes_count(kpi_html):
    return int(re.search(r'kpi-value">([\d,]+)', kpi_html).group(1).replace(',', ''))


def main():
    countries, sports = data.filter_options()
    assert len(countries) > 200 and len(sports) == 45

    # 1. No filters -> full dataset
    k, d, b, n = _overview([], [], [])
    vals = re.findall(r'kpi-value">([\d,]+)', k)
    assert vals[0] == "11,113" and vals[3] == "2,315" and vals[4] == "329", vals
    assert len(d.data[0].values) == 3  # donut has G/S/B

    # 2. Single country
    fra = next(c for c in countries if c[0] == "France")
    k, d, b, n = _overview([fra[1]], [], [])
    assert athletes_count(k) == 601
    assert sum(d.data[0].values) == 64  # France: 16+26+22 award-level medals

    # 3. Single sport
    k, d, b, n = _overview([], ["Athletics"], [])
    assert athletes_count(k) == 2018

    # 4. Combined filters
    k, d, b, n = _overview([], ["Judo"], ["Gold"])
    assert athletes_count(k) == 27

    # 5. Impossible filter -> empty but no crash
    k, d, b, n = _overview(["XXX"], [], [])
    assert athletes_count(k) == 0

    # 6. Clear restores defaults (8 filter inputs cleared + 20 dashboard outputs)
    out = _clear(None, None, None, None, None, None, None, None)
    assert out[0] == [] and out[1] == [] and out[2] == [] and out[3] == ""
    assert out[4] == "2024-07-24" and out[7] == "All venues"
    k2 = out[8]
    assert athletes_count(k2) == 11113
    assert len(out) == 28

    # ---------------- Task 11.2: global & continental ----------------

    # 7. Geo coverage: every NOC has a continent; all medals classified
    gm = data.geo_map()
    assert gm["continent_name"].notna().all() and gm["continent_name"].nunique() == 5
    g_all = data.continent_awards([], [], [])
    assert len(g_all) == 1044
    assert g_all["continent_name"].notna().all()  # no unclassified records
    assert int(g_all["continent_name"].value_counts().sum()) == 1044

    # 8. NOC->continent unique: one row per NOC code
    assert not gm["noc_code"].duplicated().any()

    # 9. ISO3 conversion coverage for NOCs that actually won medals:
    #    only AIN/EOR unmapped, no duplicate ISO3 among mapped codes
    medal_nocs = set(data.medals()["country_code"].unique())
    gm_med = gm[gm["noc_code"].isin(medal_nocs)]
    assert gm_med["iso3"].isna().sum() == 2
    assert set(gm_med.loc[gm_med["iso3"].isna(), "noc_code"]) == {"AIN", "EOR"}
    assert not gm_med["iso3"].dropna().duplicated().any()

    # 10. Continental totals == award-level totals (incl. polygon-less NOCs)
    cont_sum = g_all.groupby("continent_name").size()
    assert cont_sum.sum() == len(data.medals()) == 1044

    # 11. Country (polygon) aggregation == awards minus unmapped polygons
    mapped = g_all[g_all["iso3"].notna() & (g_all["iso3"] != "")]
    unmapped_awards = sum(u["awards"] for u in data.unmapped_polygons(g_all))
    assert len(mapped) + unmapped_awards == 1044

    # 12. Medal-type sums agree with filtered records
    g_gold = data.continent_awards([], [], ["Gold"])
    assert len(g_gold) == int((data.medals()["medal_type"] == "Gold Medal").sum())

    # 13. _global outputs respond to filters
    m1, t1, b1, n1 = _global([], [], [])
    assert len(m1.data) == 1 and len(t1.data) == 1 and len(b1.data) == 3
    m2, t2, b2, n2 = _global(["FRA"], ["Judo"], ["Gold"])
    # France Judo gold = 2 awards; only Europe bar nonzero
    gold_y = b2.data[0].y
    assert sum(gold_y) == 2
    m3, t3, b3, n3 = _global(["XXX"], [], [])
    assert len(m3.layout.annotations) >= 1 or m3.data == ()  # empty state, no crash

    # 14. Empty continent filter edge already covered; clear restores global too
    out = _clear(None, None, None, None, None, None, None, None)
    assert len(out) == 28

    # ---------------- Task 11.3: athlete profiles ----------------

    from .dashboard import (_do_search, _show_profile, _athlete_stats,
                            _athlete_refresh, _profile_html, _update_all)

    # 15. Full-name and partial/case-insensitive search
    hits, total = data.search_athletes("fernandez", [], [], [])
    assert total == 18 and len(hits) == 18
    hits2, total2 = data.search_athletes("FERNANDEZ", [], [], [])
    assert total2 == total
    hits3, _ = data.search_athletes("simone biles", [], [], [])
    assert any("BILES" in h.name.upper() for h in hits3.itertuples())

    # 16. Search limited to 50 with total reported
    hits4, total4 = data.search_athletes("a", [], [], [])
    assert total4 > 50 and len(hits4) == 50

    # 17. Empty search -> no matches, no crash
    hits5, total5 = data.search_athletes("zzzqqq", [], [], [])
    assert total5 == 0 and hits5.empty
    hits6, _ = data.search_athletes("", [], [], [])
    assert hits6.empty

    # 18. Profile by unique code; duplicate names resolved by code
    code = hits.iloc[0]["code"]
    p = data.athlete_profile(code)
    assert p["code"] == code and p["name"] == hits.iloc[0]["name"]
    dup = data.athletes()
    dup_names = dup[dup["name"].duplicated(keep=False)]
    assert len(dup_names) > 0  # duplicates exist; codes differ
    codes = set(dup_names["code"])
    assert len(codes) == len(dup_names)  # every row still uniquely identified

    # 19. Missing height/weight -> None (display layer shows 'not available')
    no_hw = data.athletes()
    assert no_hw["weight"].isna().sum() > 10000   # ~97% missing weight
    assert no_hw["height"].isna().sum() > 5000    # ~46% missing height
    missing = no_hw[(no_hw["height"].isna()) | (no_hw["weight"].isna())]
    pm = data.athlete_profile(missing.iloc[0]["code"])
    assert pd.isna(pm["height_cm"]) or pd.isna(pm["weight_kg"])  # NaN -> 'not available'

    # 20. Medalist status = appears in medallists (Task 6 definition)
    med = data.medallists()
    medallist_code = med["code_athlete"].iloc[0]
    pm2 = data.athlete_profile(medallist_code)
    assert pm2["is_medallist"] and len(pm2["medal_types"]) >= 1
    nonmed_code = data.athletes()
    nonmed_code = nonmed_code[~nonmed_code["code"].isin(set(med["code_athlete"]))].iloc[0]["code"]
    pm3 = data.athlete_profile(nonmed_code)
    assert not pm3["is_medallist"] and pm3["medal_types"] == []

    # 21. Age reference date: age_years == years since 2024-07-26
    ref = pd.Timestamp("2024-07-26")
    ath = data.athletes()
    calc = ((ref - ath["birth_date_dt"]).dt.days / 365.25).round(1)
    assert (ath["age_years"] - calc).abs().max() < 0.15
    assert ath["age_years"].min() >= 10 and ath["age_years"].max() <= 75  # outliers preserved

    # 22. Gender totals
    rows, total = data.gender_distribution([], [], [])
    assert total == 11113 and dict((g, n) for g, n, _ in rows) == {"Male": 5658, "Female": 5455}

    # 23. Filters propagate to athlete stats + search pool
    stats_fra = data.athlete_stats_frame(["FRA"], [], [])
    assert stats_fra["country_code"].eq("FRA").all() and len(stats_fra) == 601
    stats_judo = data.athlete_stats_frame([], ["Judo"], [])
    assert len(stats_judo) == 378
    pool_fra = set(data.athlete_pool(["FRA"], [], [])["code"])
    hits_fra, _ = data.search_athletes("a", ["FRA"], [], [])
    assert set(hits_fra["code"]) <= pool_fra

    # 24. _athlete_refresh keeps eligible selection, drops ineligible
    out_r = _athlete_refresh("", None, [], [], [])
    assert len(out_r) == 7
    # pick an athlete, then filter to a country they are NOT from -> selection cleared
    any_code = data.athletes().iloc[0]["code"]
    their_country = data.athletes().set_index("code").loc[any_code, "country_code"]
    other = next(c for c in data.filter_options()[0] if c[1] != their_country)
    out_r2 = _athlete_refresh("", any_code, [other[1]], [], [])
    dd_up = out_r2[4]
    assert dd_up.get("value") is None or dd_up["value"] is None

    # 25. _update_all returns all dashboard outputs, no crash on empty filters
    allout = _update_all([], [], [], "", None,
                         "2024-07-24", "2024-08-11", "All", "All venues")
    assert len(allout) == 20

    # ---------------- Task 11.4: competition arena & schedule ----------------

    from .dashboard import _schedule

    sch = data.schedules()
    # 26. Schedule source: expected columns, parsed timestamps, statuses
    for col in ["start_date_dt", "end_date_dt", "day", "status", "discipline",
                "event", "venue", "venue_code", "phase", "gender"]:
        assert col in sch.columns
    assert len(sch) == 3887 and sch.duplicated().sum() == 0
    assert sch["start_date_dt"].notna().all()
    assert set(sch["status"].dropna().unique()) <= {"FINISHED", "CANCELLED", "SCHEDULED"}

    # 27. Date filtering
    s_jul = data.schedule_sessions([], "2024-07-24", "2024-07-31", "All", "All venues")
    s_all = data.schedule_sessions([], "2024-07-24", "2024-08-11", "All", "All venues")
    assert 0 < len(s_jul) < len(s_all)
    assert s_jul["day"].max() <= "2024-07-31"

    # 28. Sport filter (global discipline labels)
    s_judo = data.schedule_sessions(["Judo"], "2024-07-24", "2024-08-11", "All", "All venues")
    assert len(s_judo) > 0 and s_judo["discipline"].eq("Judo").all()
    # ceremonies excluded when a sport is selected
    assert not (s_judo["discipline"].isin(["Opening Ceremony", "Closing Ceremony"])).any()

    # 29. Status filtering incl. cancelled
    s_cx = data.schedule_sessions([], "2024-07-24", "2024-08-11", "CANCELLED", "All venues")
    assert len(s_cx) > 0 and s_cx["status"].eq("CANCELLED").all()

    # 30. Venue filter uses canonical names; alias mapping verified
    assert data.schedule_canonical_venue("La Concorde 1") == "La Concorde"
    assert data.schedule_canonical_venue("BMX Stadium") == \
        "Saint-Quentin-en-Yvelines BMX Stadium"
    s_ven = data.schedule_sessions([], "2024-07-24", "2024-08-11", "All", "Nice Stadium")
    assert len(s_ven) > 0 and (s_ven["venue"].map(data.schedule_canonical_venue) == "Nice Stadium").all()

    # 31. Missing venue rows = ceremonies only
    s_nv = s_all[s_all["venue"].isna()]
    assert len(s_nv) == 2 and set(s_nv["discipline"]) == \
        {"Opening Ceremony", "Closing Ceremony"}

    # 32. Venue coordinates: all 35 venues.parquet rows mapped, valid lat/lon
    coords = data.venue_coordinates()
    vp = data.venues()
    assert set(coords.keys()) == set(vp["venue"])
    for lat, lon, _ in coords.values():
        assert -90 <= lat <= 90 and -180 <= lon <= 180
    # Paris-area venues sanity check
    assert 48.7 < coords["Stade de France"][0] < 49.0

    # 33. Venue-name matching: every non-null schedule venue resolves to a
    #     canonical coordinate entry; unmatched count reported
    sched_venues = set(s_all["venue"].dropna())
    canonical = {data.schedule_canonical_venue(v) for v in sched_venues}
    unmapped = canonical - set(coords.keys())
    assert unmapped == set(), unmapped  # 0 unmatched schedule venues
    assert len(canonical) == 34  # 35 venues minus unused Hôtel de Ville

    # 34. _schedule outputs: charts + capped table + notes
    t1, g1, m1, tab1, n1 = _schedule([], "2024-07-24", "2024-08-11", "All", "All venues")
    assert len(t1.data) == 3 and len(tab1) == 500
    t2, g2, m2, tab2, n2 = _schedule(["Judo"], "2024-07-24", "2024-08-11", "All", "All venues")
    assert len(tab2) < 500 and len(m2.data[0].lat) == 35  # map always shows all venues
    t3, g3, m3, tab3, n3 = _schedule([], "2024-07-24", "2024-08-11", "CANCELLED", "All venues")
    assert len(tab3) == len(s_cx)
    # empty result edge
    t4, g4, m4, tab4, n4 = _schedule([], "2020-01-01", "2020-01-02", "All", "All venues")
    assert len(tab4) == 0

    # ---------------- Task 11.5: machine learning tab ----------------

    from . import models as ml
    from .dashboard import _ml_predict, _ml_importance, _ml_model_change

    # 35. Both artifacts load; feature sets differ only by country_code
    pa = ml.load_model("a"); pb = ml.load_model("b")
    assert ml.MODELS["a"]["features"] == ml.FEATURES_A
    assert ml.MODELS["b"]["features"] == ml.FEATURES_B
    assert "country_code" in ml.FEATURES_A and "country_code" not in ml.FEATURES_B
    assert len(ml.FEATURES_A) == 10 and len(ml.FEATURES_B) == 9

    # 36. Category options match the dashboard filter universe
    opts = ml.category_options()
    _, sports = data.filter_options()
    assert set(opts["primary_discipline"]) == set(sports)  # same 45 labels
    assert opts["gender"] == ["Female", "Male"]
    assert set(opts["function"]) == {"Athlete", "Alternate Athlete"}
    assert len(opts["country_code"]) == 206

    # 37. Valid prediction: probability in [0,1], thresholds applied
    feats, err = ml.build_features(25, 175, "Male", "FRA", "Judo",
                                   "Athlete", 3)
    assert err is None
    ra = ml.predict("a", feats); rb = ml.predict("b", feats)
    for r in (ra, rb):
        assert 0.0 <= r["probability"] <= 1.0
        assert r["predicted"] == int(r["probability"] >= r["threshold"])
    assert ra["threshold"] == 0.40 and rb["threshold"] == 0.50
    assert ra["uses_country"] and not rb["uses_country"]

    # 38. Missing height handled via height_missing flag (no imputation shown)
    feats2, _ = ml.build_features(30, None, "Female", "USA", "Swimming",
                                  "Athlete", None)
    assert feats2["height_missing"].iloc[0] == 1
    assert feats2["n_events_missing"].iloc[0] == 1
    ra2 = ml.predict("a", feats2)
    assert 0 <= ra2["probability"] <= 1

    # 39. Unknown NOC/discipline handled safely (OHE handle_unknown='ignore')
    feats3, _ = ml.build_features(25, 180, "Male", "ZZZ",
                                  "Underwater Basket Weaving", "Athlete", 2)
    for k in ("a", "b"):
        r = ml.predict(k, feats3)
        assert 0 <= r["probability"] <= 1

    # 40. age_outlier flag replicates notebook 02 rule (<15 or >50)
    f_young, _ = ml.build_features(12, 150, "Female", "CHN", "Artistic Swimming",
                                   "Athlete", 5)
    f_old, _ = ml.build_features(55, 180, "Male", "AUS", "Equestrian",
                                 "Athlete", 1)
    assert f_young["age_outlier"].iloc[0] == 1 and f_old["age_outlier"].iloc[0] == 1
    assert feats["age_outlier"].iloc[0] == 0

    # 41. Invalid inputs produce understandable errors (no crash)
    base = dict(age=25, height=None, gender="Male", country_code="FRA",
                discipline="Judo", function="Athlete", n_events=None)
    for override, expected in [
            ({"age": None}, "Age is required"),
            ({"age": 200}, "between 5 and 100"),
            ({"height": 500}, "100 and 230"),
            ({"n_events": 2.5}, "whole number"),
            ({"gender": None}, "Gender is required"),
            ({"discipline": None}, "discipline is required")]:
        kw = {**base, **override}
        _, err = ml.build_features(**kw)
        assert err and expected.lower() in err.lower(), (override, err)

    # 42. _ml_predict: valid -> HTML card; missing required -> error HTML;
    #     Model A without country -> error
    html = _ml_predict("a", 25, 175, "Male", "FRA", "Judo", "Athlete", 3)
    assert "Medalist" in html or "Non-medalist" in html
    assert "validated predictor" in html
    assert _ml_predict("a", 25, 175, "Male", None, "Judo", "Athlete", 3) \
        .find("requires a Country/NOC") >= 0
    assert _ml_predict("b", None, 175, "Male", None, "Judo", "Athlete", 3) \
        .find("Invalid input") >= 0

    # 43. Explainability charts render for both models
    for k in ("a", "b"):
        fig = _ml_importance(k)
        assert len(fig.data) == 1 and len(fig.data[0].y) == 15
    upd, fig_b = _ml_model_change("b")
    assert upd["visible"] is False  # country hidden for Model B
    upd_a, _ = _ml_model_change("a")
    assert upd_a["visible"] is True

    # 44. Verified metrics present in metadata (displayed, not recomputed)
    meta = ml.metadata()
    assert meta["models"]["model_a_known_country"]["test_metrics"]["pr_auc"] == 0.7464
    assert meta["models"]["model_b_unseen_country"]["test_metrics"]["pr_auc"] == 0.3085
    assert meta["models"]["model_a_known_country"]["recommended_threshold"] == 0.4
    assert meta["models"]["model_b_unseen_country"]["recommended_threshold"] == 0.5

    # ---------------- Task 12.3: saved clustering & regression artifacts ----------------

    from . import experiments as exp
    from .dashboard import (_cluster_overview_md, _cluster_profile_html,
                            _cluster_static_figures, _cluster_sizes_fig,
                            _reg_overview_md, _reg_metrics_frame,
                            _reg_cv_markdown, _reg_coef_frame,
                            _reg_static_figures, _reg_plots)
    from . import charts as ch

    # 45. Clustering artifacts load; expected clusters; sizes sum to 5,078
    prof = exp.cluster_profiles()
    cm = exp.cluster_metrics()
    assert set(prof["cluster"]) == {0, 1, 2}
    assert int(prof["n"].sum()) == 5078
    assert cm["k_selected"] == 3
    assert int(sum(cm["cluster_sizes"].values())) == 5078
    # silhouette values match saved outputs (K=2/3/4 on Approach B)
    sil = {r["k"]: r["silhouette"] for r in cm["scan_b"]}
    assert abs(sil[2] - 0.341) < 0.001 and abs(sil[3] - 0.335) < 0.001 \
        and abs(sil[4] - 0.322) < 0.001
    # medalist % present but descriptive only
    assert prof["medal_pct"].between(0, 100).all()
    # PCA figure exists and is a real PNG
    pca_path = exp.cluster_figure("pca")
    assert pca_path and open(pca_path, "rb").read(4) == b"\x89PNG"

    # 46. Cluster UI helpers render
    md_c = _cluster_overview_md()
    assert "5,078" in md_c and "K=3" in md_c and "45.7" in md_c
    html0 = _cluster_profile_html(0)
    assert "Cluster 0" in html0 and "95.9" in html0  # female-dominated profile
    html2 = _cluster_profile_html(2)
    assert "32.4" in html2  # oldest cluster mean age
    pf, sf, cerr = _cluster_static_figures()
    assert len(pf.data) >= 1 and len(sf.data) >= 1 and cerr is None
    assert len(_cluster_sizes_fig().data) == 1

    # 47. Regression artifacts load; population facts verified
    rm = exp.regression_metrics()
    rcv = exp.regression_cv()
    rpred = exp.regression_predictions()
    rfi = exp.regression_importance()
    assert set(rm["R2"].keys()) == {"Dummy (mean)", "Linear Regression",
                                   "Random Forest", "RF (log1p target)"}
    assert len(rpred["country_code"].unique()) == 42  # test NOCs
    assert len(rpred) == 168  # 42 x 4 models
    # official medal sum preserved: positive predictions' actuals sum <= 1043
    actual = rpred[rpred["model"] == "Random Forest"].set_index("country_code")["actual_Total"]
    assert actual.sum() <= 1043
    # feature importance matches saved CSV (top feature = n_events)
    fi = rfi.copy(); fi.columns = ["feature", "importance"]
    assert fi.sort_values("importance", ascending=False).iloc[0]["feature"] == "n_events"
    assert abs(fi.set_index("feature").loc["n_events", "importance"] - 0.258) < 0.01

    # 48. Regression UI helpers render; CV labels distinguish method
    md_r = _reg_overview_md()
    assert "206" in md_r and "1,043" in md_r
    frame = _reg_metrics_frame()
    assert len(frame) == 4 and list(frame.columns)[-1].startswith("CV R²")
    assert "out-of-fold" in _reg_cv_markdown()
    assert "expm1" in _reg_cv_markdown()  # log model labelled original-scale
    coef = _reg_coef_frame()
    assert len(coef) == 7
    cf, impf, rerr = _reg_static_figures()
    assert len(cf.data) >= 1 and len(impf.data) == 1 and rerr is None
    # model selector drives both saved-prediction charts
    pp, rr = _reg_plots("Dummy (mean)")
    assert len(pp.data) == 2 and len(rr.data) == 1  # scatter+diagonal / resid
    pp2, rr2 = _reg_plots("RF (log1p target)")
    assert len(pp2.data) == 2

    # 49. Missing artifacts produce clear error states (monkeypatch path)
    orig = exp.CLUSTER_PROFILES
    exp.CLUSTER_PROFILES = exp.ROOT / "reports" / "does_not_exist.csv"
    exp._cache.pop("cluster_profiles", None)
    try:
        _cluster_profile_html(0)
        pf2, sf2, e2 = _cluster_static_figures()
        assert e2 is not None and "unavailable" in e2
    finally:
        exp.CLUSTER_PROFILES = orig
        exp._cache.pop("cluster_profiles", None)
    orig2 = exp.REG_PREDICTIONS
    exp.REG_PREDICTIONS = exp.ROOT / "reports" / "nope.csv"
    exp._cache.pop("reg_preds", None)
    try:
        pp3, rr3 = _reg_plots("Random Forest")
        assert len(pp3.layout.annotations) >= 1  # empty notice figure
    finally:
        exp.REG_PREDICTIONS = orig2
        exp._cache.pop("reg_preds", None)

    # 50. New chart builders produce valid figures
    assert len(ch.cluster_profile_chart(prof).data) >= 3
    assert len(ch.silhouette_chart(cm["scan_b"], cm["agglo_b"]).data) == 2
    assert len(ch.regression_pred_chart(rpred, "Random Forest").data) == 2
    assert len(ch.regression_resid_chart(rpred, "Random Forest").data) == 1
    assert len(ch.regression_compare_chart(rm).data) == 3  # 3 metric panels

    # ---------------- Task 13.9: W&B inference monitoring ----------------

    import os
    from . import monitoring as mon
    from .dashboard import _ml_predict_ui, _ml_feedback

    # 51. Disabled by default: status reports disabled, events still safe
    old_env = os.environ.pop("WANDB_LOG_INFERENCE", None)
    mon.reset_for_tests()
    try:
        assert mon.enabled() is False
        assert "disabled" in mon.status().lower()
        # event construction works without W&B (anonymous, coarse)
        eid = mon.log_prediction("a", 0.62, 1, 0.40, 12.3,
                                 25, 175, "Male", "FRA", "Judo",
                                 "Athlete")
        assert eid and eid.startswith("evt-")
        ev = list(mon._events)[-1]
        # privacy: no names/IDs/free text anywhere in the event
        blob = str(ev).lower()
        for banned in ("name", "code_athlete", "athlete_code"):
            assert banned not in ev
        assert set(ev) == {"event_id", "seq", "timestamp_utc", "model",
                           "predicted_class", "probability", "threshold",
                           "latency_ms", "age_bin", "height_bin", "gender",
                           "country_code", "discipline", "function"}
        assert ev["model"] == "a" and ev["threshold"] == 0.40
        assert ev["age_bin"] == "18-25" and ev["height_bin"] == "175-189"
        assert ev["predicted_class"] == 1 and 0 <= ev["probability"] <= 1
        assert ev["latency_ms"] > 0
        # feedback association + summary
        assert mon.submit_feedback(1) is True
        assert mon.submit_feedback(0) is False      # no-feedback ignored
        assert mon.submit_feedback("x") is False    # invalid ignored
        pos, neg, n = mon.feedback_summary()
        assert (pos, neg, n) == (1, 0, 1)
        mon.reset_for_tests()
        assert mon.submit_feedback(1) is False      # no event -> False
    finally:
        if old_env is not None:
            os.environ["WANDB_LOG_INFERENCE"] = old_env
        mon.reset_for_tests()

    # 52. Binning edge cases
    assert mon.age_bin(17) == "<18" and mon.age_bin(18) == "18-25"
    assert mon.age_bin(26) == "26-35" and mon.age_bin(51) == ">50"
    assert mon.age_bin(None) == "unknown"
    assert mon.height_bin(None) == "missing" and mon.height_bin(200) == ">=190"
    assert mon.height_bin(160) == "160-174"

    # 53. _ml_predict_ui: valid prediction logs an event + returns 3 outputs;
    #     invalid input returns error HTML and logs nothing
    mon.reset_for_tests()
    html_u, status_md, fb_md = _ml_predict_ui(
        "b", 28, None, "Female", None, "Swimming", "Athlete", 4)
    assert "Non-medalist" in html_u or "Medalist" in html_u
    assert "disabled" in status_md.lower()
    assert len(mon._events) == 1
    ev2 = list(mon._events)[0]
    assert ev2["model"] == "b" and ev2["threshold"] == 0.50
    assert ev2["height_bin"] == "missing"
    assert ev2["country_code"] == "none"      # Model B form had no country
    n_before = len(mon._events)
    html_bad, _, _ = _ml_predict_ui("a", 25, 175, "Male", None,
                                    "Judo", "Athlete", 3)
    assert "requires a Country/NOC" in html_bad
    assert len(mon._events) == n_before       # invalid input not logged
    # feedback via UI helper associates with the last event
    assert "recorded" in _ml_feedback(1)
    mon.reset_for_tests()

    # 54. W&B unavailable path: enabled flag but init fails -> no crash,
    #     status says unavailable, prediction still works
    os.environ["WANDB_LOG_INFERENCE"] = "1"
    mon.reset_for_tests()
    # force failure by monkeypatching wandb.init inside monitoring
    import sys, types
    fake_wandb = types.ModuleType("wandb")
    def _boom(**kw):
        raise RuntimeError("no auth")
    fake_wandb.init = _boom
    real_wandb = sys.modules.get("wandb")
    sys.modules["wandb"] = fake_wandb
    try:
        html_u2, status_md2, _ = _ml_predict_ui(
            "a", 25, 175, "Male", "FRA", "Judo", "Athlete", 3)
        assert "Medalist" in html_u2 or "Non-medalist" in html_u2
        assert "unavailable" in status_md2.lower()
        assert len(mon._events) == 1          # event still buffered locally
    finally:
        if real_wandb is not None:
            sys.modules["wandb"] = real_wandb
        else:
            del sys.modules["wandb"]
        os.environ.pop("WANDB_LOG_INFERENCE", None)
        mon.reset_for_tests()

    # 55. Existing classification output unchanged: _ml_predict still returns
    #     the same HTML card as the core path (monitoring not involved)
    from .dashboard import _ml_predict_core
    assert _ml_predict("a", 25, 175, "Male", "FRA", "Judo", "Athlete", 3) \
        == _ml_predict_core("a", 25, 175, "Male", "FRA", "Judo",
                            "Athlete", 3)[0]

    # ---------------- Task 13.10: assignment compliance ----------------

    # 56. Medal Type control is a CheckboxGroup (assignment requirement);
    #     Country/Sport remain multiselect Dropdowns
    import inspect
    from . import dashboard as dash_mod
    src = inspect.getsource(dash_mod)
    assert "gr.CheckboxGroup" in src
    assert 'label="Medal type"' in src
    # the medal control must not be a Dropdown anymore
    assert "medal_dd = gr.Dropdown" not in src
    assert "medal_dd = gr.CheckboxGroup" in src
    assert src.count("multiselect=True") >= 2  # country + sport still multiselect

    # 57. Treemap is Continent -> Country -> Sport -> Medal (4 levels)
    tfig = ch.continent_treemap(g_all)
    tids = list(tfig.data[0].ids)
    assert any(i.startswith("C::") for i in tids)
    assert any(i.startswith("K::") for i in tids)
    assert any(i.startswith("S::") for i in tids)
    assert any(i.startswith("M::") for i in tids)   # medal leaf level
    # every medal leaf's parent is a sport node -> hierarchy is consistent
    parents = list(tfig.data[0].parents)
    m_idx = [i for i, x in enumerate(tids) if x.startswith("M::")]
    assert all(parents[i].startswith("S::") for i in m_idx)
    # medal filter still works with checkbox-style list input
    g_f = data.continent_awards([], [], ["Gold"])
    assert set(g_f["medal_type"].unique()) == {"Gold Medal"}

    # ---------------- Task 13.16.5: interactive country regression ----------

    from . import regmodel
    from .dashboard import _reg_predict
    import numpy as np

    # 58. Both artifacts load; all 206 NOCs offered
    opts = regmodel.country_options()
    assert len(opts) == 206
    nocs = [v for _, v in opts]
    assert "USA" in nocs and "FRA" in nocs and "AFG" in nocs
    for var in ("plain", "log1p"):
        regmodel.load_model(var)  # must not raise
    assert set(regmodel._cache) == {
        "country_regressor_plain.joblib", "country_regressor_log1p.joblib"}

    # 59. Real inference: finite predictions, correct actuals, partition labels
    r_usa = regmodel.predict("USA", "plain")
    assert np.isfinite(r_usa["raw_estimate"])
    assert r_usa["actual_total"] == 126 and r_usa["partition"] == "training"
    r_fra = regmodel.predict("FRA", "plain")
    assert r_fra["actual_total"] == 64 and r_fra["partition"] == "held-out test"
    r_usa_l = regmodel.predict("USA", "log1p")
    assert np.isfinite(r_usa_l["raw_estimate"])
    # zero-medal NOC
    r_afg = regmodel.predict("AFG", "plain")
    assert r_afg["actual_total"] == 0 and r_afg["estimate"] >= 0

    # 60. Feature order + aggregation match notebook 08 definitions
    assert list(r_usa["features"].keys()) == regmodel.FEATURE_COLS
    f = r_usa["features"]
    assert f["n_athletes"] == 619.0 and f["n_female"] == 328.0
    assert abs(f["pct_female"] - 328 / 619) < 1e-9
    assert f["n_events"] > f["n_disciplines"] > 0

    # 61. Dashboard callback returns HTML card + feature table; bad NOC safe
    html, fdf = _reg_predict("USA", "plain")
    assert "Estimated Paris 2024 medal total" in html
    assert "126" in html and "training" in html
    assert list(fdf["feature"]) == regmodel.FEATURE_COLS
    html_bad, fdf_bad = _reg_predict("XXX", "plain")
    assert "Unknown NOC" in html_bad and len(fdf_bad) == 0

    # 61a-bis. Task 13.16.11: insufficient-data validation still surfaces
    real_idx = regmodel._build_country_index()
    saved_index = regmodel._country_index
    try:
        bad = dict(real_idx)
        e = dict(real_idx["USA"])
        e["features"] = dict(e["features"])
        e["features"]["n_athletes"] = float("nan")
        bad["NANX"] = e
        regmodel._country_index = bad
        html_nan, fdf_nan = _reg_predict("NANX", "plain")
        assert "Insufficient delegation data" in html_nan
        assert len(fdf_nan) == 0
    finally:
        regmodel._country_index = saved_index
    html_log, _ = _reg_predict("FRA", "log1p")
    assert "log1p" in html_log and "held-out test" in html_log

    # 61b. Task 13.16.10: inference failures must not leak internals
    real_load = regmodel.load_model
    try:
        regmodel._cache.clear()
        for exc in (RuntimeError(
                r"load failed: C:\Users\Mohamed\secret\model.joblib"),
                ValueError(
                r"bad input: C:\Users\Mohamed\secret\model.joblib")):
            def boom2(variant="plain", _e=exc):
                raise _e
            regmodel.load_model = boom2
            html_err, fdf_err = _reg_predict("USA", "plain")
            assert "Unable to produce an estimate right now" in html_err
            assert "Please try again later" in html_err
            assert "C:\\Users" not in html_err and "secret" not in html_err
            assert type(exc).__name__ not in html_err
            assert "Traceback" not in html_err
            assert len(fdf_err) == 0
    finally:
        regmodel.load_model = real_load
        regmodel._cache.clear()

    # 62. Classification + clustering/regression artifacts unaffected
    from . import models as cls_models
    rf_, err = cls_models.build_features(
        25, 175, "Male", "FRA", "Judo", "Athlete", 3)
    assert err is None
    assert cls_models.predict("b", rf_)
    assert exp.missing_report() == []  # every expected artifact present

    print("All smoke tests passed.")


if __name__ == "__main__":
    main()
