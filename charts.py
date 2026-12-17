"""One function per view. Change these independently during a demonstration."""
import plotly.graph_objects as go
import pandas as pd
from analysis import standings, correlations, EVENTS

INK = "#26374b"
TEAL = "#107d80"
GRID = "#e7ebef"
PALETTE = [TEAL, "#e07b37", "#5762bd", "#bb4871", "#529542", "#9351aa"]
SCALE = [[0, "#e3f2ef"], [.25, "#9edbd0"], [.55, "#3eaaa1"], [1, "#075562"]]


def base(fig, left=36, bottom=29):
    fig.update_layout(
        template="none", autosize=True, paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Arial, sans-serif", size=11, color=INK),
        hoverlabel=dict(bgcolor=INK, font_color="white", bordercolor=INK),
        margin=dict(l=left, r=16, b=bottom, t=7), showlegend=False,
        xaxis=dict(gridcolor=GRID, zeroline=False, fixedrange=True, tickfont_size=10),
        yaxis=dict(gridcolor=GRID, zeroline=False, fixedrange=True, tickfont_size=10))
    return fig


def empty(message="No editions in this period"):
    fig = base(go.Figure())
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig.add_annotation(text=message, showarrow=False, x=.5, y=.5,
                              xref="paper", yref="paper", font_color="#68798b")


def world(d, table, picked):
    iso = d.drop_duplicates("country").set_index("country").code
    t = table
    fig = go.Figure(go.Choropleth(
        locations=iso.reindex(t.index), z=t.score, text=t.index,
        colorscale=SCALE, zmin=0, zmax=max(1, table.score.max()),
        showscale=False, marker_line_color="#ffffff", marker_line_width=.45,
        hovertemplate="%{text}<br>Index  %{z:.1f}<extra></extra>"))
    if picked:
        fig.add_choropleth(locations=iso.reindex(picked), z=table.loc[picked,"score"],
                           text=picked, colorscale=SCALE, zmin=0,zmax=max(1,table.score.max()),
                           marker_line_color="#e07b37",marker_line_width=2,showscale=False,
                           hovertemplate="%{text}<br>Index  %{z:.1f}<extra></extra>")
    base(fig, 1, 0)
    fig.update_layout(margin=dict(l=0,r=0,b=0,t=0))
    fig.update_geos(projection_type="natural earth", showframe=False, showcountries=True,
                    countrycolor="white", showcoastlines=False, showland=True,
                    landcolor="#e8ebee", bgcolor="white", lataxis_range=[-57, 84])
    return fig


def ranking(d, table, picked, colors):
    t = (table.loc[table.index.isin(picked)] if picked else table).head(8).iloc[::-1]
    details = []
    for name in t.index:
        g = d[d.country == name]
        text = []
        if g.medals.notna().any():
            text.append(f"{int(g.medals.sum())} medals · {int(g.gold.sum())} gold")
        if g.stage.notna().any():
            text.append(f"{g.stage.count()} World Cups · {g.stage.eq(6).sum()} titles")
        details.append("<br>".join(text))
    fig = go.Figure(go.Bar(
        x=t.score, y=t.index, orientation="h", text=t.score.map("{:.1f}".format),
        textposition="outside", textfont_size=11, cliponaxis=False,
        marker_color=[colors.get(n, "#9bcac8") for n in t.index],
        customdata=details,hovertemplate="%{y}<br>Index  %{x:.2f}<br>%{customdata}<extra></extra>"))
    base(fig, 8, 4)
    fig.update_layout(bargap=.35)
    fig.update_yaxes(automargin=True, showgrid=False, ticks="outside", tickcolor="white")
    fig.update_xaxes(visible=False, range=[0, max(1,t.score.max())*1.22])
    return fig


def trends(d, colors):
    fig = base(go.Figure(), 31, 26)
    series = pd.DataFrame({decade: standings(g).score for decade,g in d.groupby("decade")})
    for name,color in colors.items():
        fig.add_scatter(x=[f"{y}s" for y in series.columns], y=series.loc[name], name=name,
                        mode="markers+lines", marker_size=7, line=dict(width=2.3,color=color),
                        hovertemplate=name+"<br>%{x} · %{y:.1f}<extra></extra>")
    fig.update_xaxes(showgrid=False,type="category")
    fig.update_yaxes(rangemode="tozero", nticks=5)
    return fig


def scatter(d, field, colors):
    pairs = d.dropna(subset=[field])
    if pairs.empty:
        return empty("No matched observations"), "No matched records"
    # Each dot uses the same matched appearances on both axes.
    t = pairs.groupby("country").agg(x=(field,"mean"), y=("score","mean"), n=("year","size"))
    fig = base(go.Figure(), 33, 29)
    for highlighted in [False, True]:
        g = t[t.index.isin(colors) == highlighted]
        if g.empty:
            continue
        fig.add_scatter(
            mode="markers", x=g.x, y=g.y, text=g.index, customdata=g.n,
            marker=dict(size=10 if highlighted else 7, opacity=1 if highlighted else .68,
                        color=[colors.get(n,"#74b6b5") for n in g.index],
                        line=dict(width=.7,color="white")),
            hovertemplate="%{text}<br>Mean score  %{y:.1f}<br>" +
                ("GDP  $%{x:.3s}" if field=="gdp" else "Population  %{x:.3s}") +
                "<br>%{customdata} appearances<extra></extra>")
    fig.update_xaxes(type="log", tickmode="array",tickvals=[10**k for k in range(3,16)],
                     ticktext=[("$" if field=="gdp" else "") + str(10**(k%3)) +
                               ["k","M","B","T","Q"][k//3-1] for k in range(3,16)],
                     showgrid=False, automargin=True)
    fig.update_yaxes(range=[-max(1,t.y.max())*.055, max(1,t.y.max())*1.1],nticks=5)
    rho = correlations(d,field)
    return fig, (f"ρ {rho:+.2f}" if rho is not None else "ρ unavailable")


def heatmap(table, picked):
    t = (table.loc[table.index.isin(picked)] if picked else table).head(8)
    values = t.drop(columns="score")
    fig = go.Figure(go.Heatmap(
        x=values.columns, y=values.index, z=values.to_numpy(),
        colorscale=SCALE, zmin=0, zmax=max(1,values.max().max()), showscale=False,
        xgap=3, ygap=3, texttemplate="%{z:.1f}", textfont_size=11, hoverongaps=False,
        hovertemplate="%{y} · %{x}<br>Index  %{z:.2f}<extra></extra>"))
    base(fig, 8, 6)
    fig.update_layout(margin_t=24)
    fig.update_yaxes(autorange="reversed",automargin=True,showgrid=False,
                     ticks="outside",tickcolor="white")
    fig.update_xaxes(side="top",showgrid=False)
    return fig
