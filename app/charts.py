"""Plotly figure builders for the dashboard."""
import pandas as pd
import plotly.graph_objects as go

from .data import MEDAL_SHORT, MEDAL_TYPES, MEDAL_SHORT_INV

GOLD = "#B08D2E"
SILVER = "#9AA0A6"
BRONZE = "#A97142"
MEDAL_COLORS = {"Gold": GOLD, "Silver": SILVER, "Bronze": BRONZE}


def medal_donut(counts):
    """counts: dict short-name -> int. Returns a donut figure."""
    labels = [m for m in ["Gold", "Silver", "Bronze"] if counts.get(m, 0) > 0]
    values = [counts.get(m, 0) for m in labels]
    colors = [MEDAL_COLORS[m] for m in labels]
    total = sum(values)
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.55,
        marker_colors=colors,
        textinfo="label+percent",
        hovertemplate="%{label}: %{value} (%{percent})<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text=f"Medal distribution<br><sup>{total:,} medal records</sup>",
                   font=dict(size=16)),
        margin=dict(t=70, b=20, l=20, r=20),
        showlegend=True,
        legend=dict(orientation="h", y=-0.05),
    )
    return fig


def top10_standings(df, medal_cols):
    """df: medals_total rows already filtered by country.
    medal_cols: list of full medal column names to rank by (sum of selected)."""
    fig = go.Figure()
    medals_order = ["Gold Medal", "Silver Medal", "Bronze Medal"]
    short = [MEDAL_SHORT[m] for m in medals_order]
    colors = {"Gold": GOLD, "Silver": SILVER, "Bronze": BRONZE}
    top = df.copy()
    top["_rank"] = top[medal_cols].sum(axis=1) if medal_cols else top["Total"]
    top = top.sort_values("_rank", ascending=False).head(10).iloc[::-1]
    for col, name in zip(medals_order, short):
        fig.add_trace(go.Bar(
            y=top["country_long"], x=top[col], name=name,
            marker_color=colors[name],
            hovertemplate=f"{name}: %{{x}}<extra>%{{y}}</extra>",
        ))
    fig.update_layout(
        title="Top 10 medal standings",
        barmode="stack",
        margin=dict(t=50, b=20, l=10, r=20),
        xaxis_title="Medals", yaxis_title=None,
        legend=dict(orientation="h", y=1.12, x=0),
        height=420,
    )
    return fig


def empty_notice_figure(message="No data matches the current filters"):
    fig = go.Figure()
    fig.add_annotation(text=message, x=0.5, y=0.5, xref="paper", yref="paper",
                       showarrow=False, font=dict(size=16, color="#666"))
    fig.update_layout(xaxis_visible=False, yaxis_visible=False,
                      margin=dict(t=40, b=20, l=20, r=20), height=380)
    return fig


# ------------------------------------------------- Task 11.2: global/continental

def world_choropleth(g):
    """g: filtered award-level rows from data.medals_geo().
    Colors ISO-3 countries by medal award count; NOCs without a polygon
    (AIN, EOR) are excluded here but kept in continental totals."""
    geo = g[g["iso3"].notna() & (g["iso3"] != "")]
    if geo.empty:
        return empty_notice_figure("No mappable medal awards match the filters")
    agg = (geo.groupby(["iso3", "country_code", "country_long", "continent_name"],
                       as_index=False)
           .size().rename(columns={"size": "awards"}))
    agg["hover"] = (agg["country_long"].fillna(agg["country_code"]) +
                    "<br>NOC: " + agg["country_code"] +
                    "<br>Continent: " + agg["continent_name"].fillna("Unclassified") +
                    "<br>Medal awards: %{z}")
    fig = go.Figure(go.Choropleth(
        locations=agg["iso3"], z=agg["awards"], text=agg["hover"],
        colorscale="Blues", colorbar=dict(title="Awards", thickness=12),
        marker_line_color="white", marker_line_width=0.4,
        hoverinfo="text",
    ))
    fig.update_layout(
        title=dict(text=f"World medal awards<br><sup>{int(agg['awards'].sum()):,} awards across "
                        f"{agg['iso3'].nunique()} countries</sup>", font=dict(size=16)),
        geo=dict(projection_type="natural earth", showframe=False,
                 showcoastlines=False, showcountries=True,
                 countrycolor="#d1d5db", landcolor="#f8fafc"),
        margin=dict(t=70, b=10, l=10, r=10), height=560,
    )
    return fig


def continent_treemap(g):
    """Continent -> Country -> Sport -> Medal -> award count (award-level)."""
    if g.empty:
        return empty_notice_figure("No medal awards match the filters")
    t = g.copy()
    t["medal_short"] = t["medal_type"].map(MEDAL_SHORT).fillna(t["medal_type"])
    t = (t.groupby(["continent_name", "country_long", "sport", "medal_short"],
                   dropna=False)
         .size().reset_index(name="awards"))
    t["continent_name"] = t["continent_name"].fillna("Unclassified")
    t["country_long"] = t["country_long"].fillna("Unknown")
    t["medal_short"] = t["medal_short"].fillna("Unknown")

    ids, labels, parents, values = [], [], [], []
    cont_tot = t.groupby("continent_name")["awards"].sum()
    for cname, tot in cont_tot.items():
        ids.append(f"C::{cname}"); labels.append(cname)
        parents.append(""); values.append(int(tot))
    ctry = (t.groupby(["continent_name", "country_long"], as_index=False)
            ["awards"].sum())
    for r in ctry.itertuples():
        ids.append(f"K::{r.continent_name}|{r.country_long}")
        labels.append(r.country_long)
        parents.append(f"C::{r.continent_name}")
        values.append(int(r.awards))
    sport_tot = (t.groupby(["continent_name", "country_long", "sport"],
                           as_index=False)["awards"].sum())
    for r in sport_tot.itertuples():
        ids.append(f"S::{r.continent_name}|{r.country_long}|{r.sport}")
        labels.append(r.sport)
        parents.append(f"K::{r.continent_name}|{r.country_long}")
        values.append(int(r.awards))
    for r in t.itertuples():
        ids.append(f"M::{r.continent_name}|{r.country_long}|{r.sport}|{r.medal_short}")
        labels.append(r.medal_short)
        parents.append(f"S::{r.continent_name}|{r.country_long}|{r.sport}")
        values.append(int(r.awards))

    fig = go.Figure(go.Treemap(
        ids=ids, labels=labels, parents=parents, values=values,
        branchvalues="total",
        textinfo="label+value",
        hovertemplate="<b>%{label}</b><br>Medal awards: %{value}<extra></extra>",
        marker=dict(colorscale="Blues", line=dict(width=0.5, color="#fff")),
    ))
    fig.update_layout(
        title="Medal awards by continent → country → sport → medal",
        margin=dict(t=50, b=10, l=10, r=10), height=520,
    )
    return fig


def continent_medal_bars(g):
    """Grouped bars: medal-type awards per continent (award-level)."""
    if g.empty:
        return empty_notice_figure("No medal awards match the filters")
    t = g.copy()
    t["continent_name"] = t["continent_name"].fillna("Unclassified")
    t["medal_short"] = t["medal_type"].map(MEDAL_SHORT).fillna(t["medal_type"])
    piv = (t.pivot_table(index="continent_name", columns="medal_short",
                         values="country_code", aggfunc="size", fill_value=0)
           .reindex(columns=["Gold", "Silver", "Bronze"], fill_value=0))
    order = piv.sum(axis=1).sort_values(ascending=False).index
    piv = piv.loc[order]
    fig = go.Figure()
    for m in ["Gold", "Silver", "Bronze"]:
        fig.add_trace(go.Bar(
            x=piv.index, y=piv[m], name=m, marker_color=MEDAL_COLORS[m],
            hovertemplate=f"{m}: %{{y}} awards<extra>%{{x}}</extra>",
        ))
    fig.update_layout(
        title="Medal awards by continent and medal type",
        barmode="group",
        margin=dict(t=50, b=30, l=10, r=20), height=420,
        xaxis_title=None, yaxis_title="Medal awards",
        legend=dict(orientation="h", y=1.1, x=0),
    )
    return fig


# ------------------------------------------------- Task 11.3: athlete profiles

def _age_gender_frame(df):
    """Shared prep: drop rows without a valid age, keep gender."""
    out = df.dropna(subset=["age_years"]).copy()
    out["gender"] = out["gender"].fillna("Unknown")
    return out


def age_violin(df):
    """Age distribution by gender (violin). df = athlete_stats_frame rows."""
    d = _age_gender_frame(df)
    if d.empty:
        return empty_notice_figure("No athletes with valid birth dates match the filters")
    fig = go.Figure()
    for g, sub in d.groupby("gender"):
        fig.add_trace(go.Violin(
            x=sub["gender"], y=sub["age_years"], name=g, box_visible=True,
            meanline_visible=True, points=False,
            hovertemplate=f"{g}: age %{{y:.1f}}<extra></extra>",
        ))
    fig.update_layout(
        title="Age distribution by gender (violin)",
        margin=dict(t=50, b=30, l=10, r=20), height=380,
        xaxis_title=None, yaxis_title="Age at Paris 2024 (years)",
        showlegend=True,
    )
    return fig


def age_box(df):
    """Age distribution by gender (box plot)."""
    d = _age_gender_frame(df)
    if d.empty:
        return empty_notice_figure("No athletes with valid birth dates match the filters")
    fig = go.Figure()
    for g, sub in d.groupby("gender"):
        fig.add_trace(go.Box(
            x=sub["gender"], y=sub["age_years"], name=g,
            boxpoints="outliers", jitter=0.3, pointpos=0,
            hovertemplate=f"{g}: age %{{y:.1f}}<extra></extra>",
        ))
    fig.update_layout(
        title="Age distribution by gender (box plot)",
        margin=dict(t=50, b=30, l=10, r=20), height=380,
        xaxis_title=None, yaxis_title="Age at Paris 2024 (years)",
        showlegend=True,
    )
    return fig


def gender_bar(rows, total):
    """rows: [(gender, count, pct)] from data.gender_distribution."""
    if not rows:
        return empty_notice_figure("No athletes match the filters")
    fig = go.Figure(go.Bar(
        x=[r[0] for r in rows], y=[r[1] for r in rows],
        text=[f"{r[1]:,} ({r[2]}%)" for r in rows], textposition="outside",
        marker_color=["#4C78A8", "#F58518", "#54A24B", "#B279A2", "#9D9D9D"][:len(rows)],
        hovertemplate="%{x}: %{y:,} athletes (%{customdata:.1f}%)<extra></extra>",
        customdata=[r[2] for r in rows],
    ))
    fig.update_layout(
        title=f"Gender distribution<br><sup>{total:,} athletes</sup>",
        margin=dict(t=70, b=30, l=10, r=20), height=380,
        xaxis_title=None, yaxis_title="Athletes",
        showlegend=False,
    )
    return fig


# ------------------------------------------------- Task 11.4: arena & schedule

STATUS_COLORS = {"FINISHED": "#4C78A8", "CANCELLED": "#E45756", "SCHEDULED": "#F58518"}


def daily_timeline(df):
    """Sessions per day, stacked by status (always readable)."""
    if df.empty:
        return empty_notice_figure("No sessions match the filters")
    d = df.copy()
    d["status"] = d["status"].fillna("UNKNOWN")
    piv = d.pivot_table(index="day", columns="status", values="venue",
                        aggfunc="size", fill_value=0)
    for c in ["FINISHED", "CANCELLED", "SCHEDULED"]:
        if c not in piv.columns:
            piv[c] = 0
    piv = piv.sort_index()[["FINISHED", "CANCELLED", "SCHEDULED"]]
    fig = go.Figure()
    for c in piv.columns:
        fig.add_trace(go.Bar(x=piv.index, y=piv[c], name=c,
                             marker_color=STATUS_COLORS.get(c, "#999")))
    fig.update_layout(
        title="Competition sessions per day",
        barmode="stack", margin=dict(t=50, b=30, l=10, r=20), height=380,
        xaxis_title=None, yaxis_title="Sessions", legend_orientation="h",
        legend=dict(orientation="h", y=1.1, x=0),
    )
    return fig


def session_gantt(df):
    """Gantt of individual sessions (venue x time). Only rendered when the
    filtered set is small enough to stay readable (<= 400 sessions)."""
    if df.empty:
        return empty_notice_figure("No sessions match the filters")
    if len(df) > 400:
        return empty_notice_figure(
            f"{len(df):,} sessions is too many for a readable Gantt view.\n"
            "Narrow the date range, pick a sport, or select a venue.")
    return _gantt_from(df)


def _gantt_from(df):
    import plotly.express as px
    d = df.copy()
    d["start"] = pd.to_datetime(d["start_date_dt"], utc=True).dt.tz_convert(None)
    d["end"] = pd.to_datetime(d["end_date_dt"], utc=True).dt.tz_convert(None)
    d["end"] = d["end"].fillna(d["start"])
    d["y"] = d["venue_c"].fillna("Ceremony / no venue")
    d["status"] = d["status"].fillna("UNKNOWN")
    d = d.sort_values(["venue_c", "start"], na_position="last")
    fig = px.timeline(d, x_start="start", x_end="end", y="y", color="status",
                      color_discrete_map=STATUS_COLORS,
                      hover_data={"event": True, "discipline": True, "phase": True,
                                  "gender": True, "day": True})
    fig.update_layout(
        title=f"Session timeline ({len(d)} sessions)",
        margin=dict(t=50, b=30, l=10, r=20), height=max(400, 22 * d["y"].nunique() + 120),
        xaxis_title=None, yaxis_title=None,
        legend=dict(orientation="h", y=1.02, x=0),
    )
    fig.update_yaxes(autorange="reversed")
    return fig


def venue_map(venue_df, counts):
    """venue_df: venues.parquet rows; counts: {canonical venue: n sessions}.
    Scattergeo markers sized by filtered session count; all 35 venues shown."""
    coords = venue_coordinates_lookup()
    rows = []
    for r in venue_df.itertuples():
        c = coords.get(r.venue)
        if c is None:
            continue
        rows.append({"venue": r.venue, "lat": c[0], "lon": c[1],
                     "note": c[2], "sessions": counts.get(r.venue, 0),
                     "sports": r.sports, "dates": f"{str(r.date_start)[:10]} → {str(r.date_end)[:10]}"})
    m = pd.DataFrame(rows)
    if m.empty:
        return empty_notice_figure("No venue coordinates available")
    m["size"] = 8 + 10 * (m["sessions"] / max(m["sessions"].max(), 1)) ** 0.5
    m["hover"] = m.apply(
        lambda r: (r["venue"] + "<br>Sessions (filtered): " + str(r["sessions"]) +
                   "<br>Sports: " + str(r["sports"]) +
                   "<br>Games window: " + r["dates"] +
                   ("<br><i>" + r["note"] + "</i>" if "approx" in str(r["note"]) else "")),
        axis=1)
    fig = go.Figure(go.Scattergeo(
        lon=m["lon"], lat=m["lat"], mode="markers+text",
        marker=dict(size=m["size"], color="#4C78A8", opacity=0.75,
                    line=dict(width=1, color="white")),
        text=m["venue"], textposition="top center",
        textfont=dict(size=9, color="#374151"),
        hovertext=m["hover"], hoverinfo="text",
    ))
    fig.update_layout(
        title="Paris 2024 competition venues",
        geo=dict(scope="europe", projection_type="mercator",
                 lonaxis=dict(range=[-6, 12]), lataxis=dict(range=[41, 52])),
        margin=dict(t=50, b=10, l=10, r=10), height=560,
        showlegend=False,
    )
    return fig


def venue_coordinates_lookup():
    from .data import venue_coordinates
    return venue_coordinates()


# ------------------------------------------------- Task 11.5: ML explainability

def feature_relevance(names, values, subtitle, top_n=15):
    """Horizontal bar of global feature relevance (importance or coefficients)."""
    names, values = list(names)[:top_n], list(values)[:top_n]
    # clean display names: strip 'num__'/'cat__' prefixes
    disp = [n.split("__")[-1] for n in names]
    signed = any(v < 0 for v in values)
    colors = (["#C44E52" if v < 0 else "#4C78A8" for v in values]
              if signed else ["#4C78A8"] * len(values))
    fig = go.Figure(go.Bar(
        x=values, y=disp, orientation="h", marker_color=colors,
        hovertemplate="%{y}: %{x:.4f}<extra></extra>",
    ))
    fig.update_layout(
        title=dict(text=f"Global feature relevance<br><sup>{subtitle}</sup>",
                   font=dict(size=14)),
        margin=dict(t=80, b=20, l=10, r=20), height=460,
        xaxis_title="Coefficient" if signed else "Importance",
        yaxis=dict(autorange="reversed"), showlegend=False,
    )
    return fig


# ------------------------------------------------- Task 12.3: saved experiments

def cluster_profile_chart(profiles):
    """Cluster comparison: size, mean age/height, gender & medal shares."""
    import plotly.subplots as sp
    p = profiles.sort_values("cluster")
    fig = sp.make_subplots(rows=1, cols=3,
                           subplot_titles=("Athletes per cluster",
                                           "Mean age / height",
                                           "% female / medalist"))
    fig.add_trace(go.Bar(x=p["cluster"].astype(str), y=p["n"],
                         marker_color="#4C78A8", name="n",
                         hovertemplate="Cluster %{x}: %{y:,} athletes<extra></extra>"),
                  row=1, col=1)
    fig.add_trace(go.Bar(x=p["cluster"].astype(str), y=p["mean_age"],
                         marker_color="#F58518", name="age",
                         hovertemplate="Mean age %{y:.1f} y<extra></extra>"),
                  row=1, col=2)
    fig.add_trace(go.Bar(x=p["cluster"].astype(str), y=p["mean_height"],
                         marker_color="#54A24B", name="height",
                         hovertemplate="Mean height %{y:.1f} cm<extra></extra>"),
                  row=1, col=2)
    fig.add_trace(go.Bar(x=p["cluster"].astype(str), y=p["pct_female"],
                         marker_color="#B279A2", name="% female",
                         hovertemplate="%{y:.1f}% female<extra></extra>"),
                  row=1, col=3)
    fig.add_trace(go.Bar(x=p["cluster"].astype(str), y=p["medal_pct"],
                         marker_color="#B08D2E", name="medal %",
                         hovertemplate="%{y:.1f}% medalists (descriptive)<extra></extra>"),
                  row=1, col=3)
    fig.update_layout(title="Cluster profiles (K-Means, K=3, n=5,078)",
                      margin=dict(t=80, b=30, l=10, r=20), height=380,
                      showlegend=False)
    fig.update_yaxes(title_text="athletes", row=1, col=1)
    fig.update_yaxes(title_text="years / cm", row=1, col=2)
    fig.update_yaxes(title_text="percent", row=1, col=3)
    return fig


def cluster_sizes_chart(sizes):
    """sizes: {cluster_id: n} -> bar chart of cluster size distribution."""
    items = sorted(((int(k), int(v)) for k, v in sizes.items()))
    fig = go.Figure(go.Bar(
        x=[f"C{i}" for i, _ in items], y=[v for _, v in items],
        marker_color="#4C78A8",
        text=[f"{v:,}" for _, v in items], textposition="outside",
        hovertemplate="Cluster %{x}: %{y:,} athletes<extra></extra>"))
    fig.update_layout(title="Cluster size distribution (K=3)",
                      margin=dict(t=50, b=30, l=10, r=20), height=340,
                      yaxis_title="Athletes", showlegend=False)
    return fig


def silhouette_chart(scan_kmeans, scan_agglo):
    """K vs silhouette for K-Means and Agglomerative (Approach B)."""
    kx = [r["k"] for r in scan_kmeans]
    ky = [r["silhouette"] for r in scan_kmeans]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=kx, y=ky, mode="lines+markers", name="K-Means",
                             line=dict(color="#4C78A8"),
                             hovertemplate="K=%{x}: silhouette %{y:.3f}<extra></extra>"))
    if scan_agglo:
        ax_ = [r["k"] for r in scan_agglo]
        ay = [r["silhouette"] for r in scan_agglo]
        fig.add_trace(go.Scatter(x=ax_, y=ay, mode="lines+markers",
                                 name="Agglomerative (Ward)",
                                 line=dict(color="#E45756", dash="dash"),
                                 hovertemplate="K=%{x}: silhouette %{y:.3f}<extra></extra>"))
    best_k = kx[int(pd.Series(ky).values.argmax())]
    fig.add_vline(x=3, line_dash="dot", line_color="#F58518",
                  annotation_text="selected K=3", annotation_position="top")
    fig.update_layout(title="Silhouette score by cluster count (Approach B)",
                      margin=dict(t=60, b=30, l=10, r=20), height=380,
                      xaxis=dict(title="K", dtick=1), yaxis_title="Silhouette",
                      legend=dict(orientation="h", y=1.1, x=0))
    return fig


def regression_pred_chart(pred_df, model):
    """Actual vs predicted Total medals for one saved model."""
    d = pred_df[pred_df["model"] == model]
    if d.empty:
        return empty_notice_figure(f"No test predictions available for {model}")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=d["actual_Total"], y=d["predicted_Total"],
                             mode="markers", marker=dict(color="#4C78A8", size=8),
                             hovertemplate=("%{customdata}<br>Actual: %{x} "
                                            "medals<br>Predicted: %{y:.1f}<extra></extra>"),
                             customdata=d["country_code"]))
    lim = max(d["actual_Total"].max(), d["predicted_Total"].max()) * 1.05
    fig.add_trace(go.Scatter(x=[0, lim], y=[0, lim], mode="lines",
                             line=dict(color="#999", dash="dash"),
                             hoverinfo="skip", showlegend=False))
    fig.update_layout(title=f"Actual vs predicted medal totals — {model}",
                      xaxis_title="Actual Total medals",
                      yaxis_title="Predicted Total medals",
                      margin=dict(t=60, b=30, l=10, r=20), height=420,
                      showlegend=False)
    return fig


def regression_resid_chart(pred_df, model):
    """Residuals (actual - predicted) vs predicted, for one saved model."""
    d = pred_df[pred_df["model"] == model].copy()
    if d.empty:
        return empty_notice_figure(f"No test predictions available for {model}")
    d["resid"] = d["actual_Total"] - d["predicted_Total"]
    fig = go.Figure(go.Scatter(
        x=d["predicted_Total"], y=d["resid"], mode="markers",
        marker=dict(color="#4C78A8", size=8),
        hovertemplate=("%{customdata}<br>Predicted: %{x:.1f}<br>"
                       "Residual: %{y:.1f}<extra></extra>"),
        customdata=d["country_code"]))
    fig.add_hline(y=0, line_color="#999", line_dash="dash")
    fig.update_layout(title=f"Residuals — {model}",
                      xaxis_title="Predicted Total medals",
                      yaxis_title="Actual − predicted",
                      margin=dict(t=60, b=30, l=10, r=20), height=380,
                      showlegend=False)
    return fig


def regression_compare_chart(metrics):
    """metrics: {MAE:{model:val}, RMSE:{...}, R2:{...}} -> 1x3 bars."""
    import plotly.subplots as sp
    models = list(metrics["R2"].keys())
    colors = ["#9AA0A6", "#4C78A8", "#54A24B", "#B279A2"][:len(models)]
    fig = sp.make_subplots(rows=1, cols=3,
                           subplot_titles=("R² (higher better)",
                                           "MAE (lower better)",
                                           "RMSE (lower better)"))
    for col, key, better in [(1, "R2", "high"), (2, "MAE", "low"), (3, "RMSE", "low")]:
        vals = [metrics[key][m] for m in models]
        fig.add_trace(go.Bar(x=models, y=vals, marker_color=colors,
                             name=key,
                             hovertemplate="%{x}: %{y:.3f}<extra></extra>"),
                      row=1, col=col)
        fig.update_yaxes(title_text=key, row=1, col=col)
    fig.update_layout(title="Test-set metrics by model (n=42 test NOCs)",
                      margin=dict(t=80, b=60, l=10, r=20), height=400,
                      showlegend=False, barmode="group")
    fig.update_xaxes(tickangle=-30, row=1, col=1)
    fig.update_xaxes(tickangle=-30, row=1, col=2)
    fig.update_xaxes(tickangle=-30, row=1, col=3)
    return fig


def regression_importance_chart(fi_df):
    """fi_df: saved RF feature importance (col0=name, col1=value)."""
    d = fi_df.copy()
    d.columns = ["feature", "importance"]
    d = d.sort_values("importance")
    fig = go.Figure(go.Bar(x=d["importance"], y=d["feature"],
                           orientation="h", marker_color="#54A24B",
                           hovertemplate="%{y}: %{x:.3f}<extra></extra>"))
    fig.update_layout(title="Random Forest feature importance (associations, "
                             "not causation)",
                      margin=dict(t=60, b=20, l=10, r=20), height=380,
                      xaxis_title="Importance", yaxis=dict(autorange="reversed"),
                      showlegend=False)
    return fig
