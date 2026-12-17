"""One function per view. Change these independently during a demonstration."""
import plotly.graph_objects as go
import pandas as pd
from analysis import standings, correlations, EVENTS

INK = "#263341"
BLUE = "#285988"
GRID = "#e7eaed"
PALETTE = [BLUE, "#333c47", "#7296b4", "#686f7b", "#173854", "#8c9197"]
SYMBOLS = ["circle", "square", "diamond", "triangle-up", "cross", "x"]
DASHES = ["solid", "dash", "dot", "longdash", "dashdot", "longdashdot"]
SCALE = [[0, "#eef3f8"], [.25, "#c8d9e8"], [.55, "#88aac8"], [1, "#285988"]]


def base(fig, left=36, bottom=29):
    fig.update_layout(
        template="none", autosize=True, paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Source Sans 3, Arial, sans-serif", size=12, color=INK),
        hoverlabel=dict(bgcolor=INK, font_color="white", bordercolor=INK),
        margin=dict(l=left, r=16, b=bottom, t=7), showlegend=False,
        xaxis=dict(gridcolor=GRID, zeroline=False, fixedrange=True, tickfont_size=11),
        yaxis=dict(gridcolor=GRID, zeroline=False, fixedrange=True, tickfont_size=11))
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
                           marker_line_color="#162334",marker_line_width=2,showscale=False,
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
        textposition="outside", textfont_size=12, cliponaxis=False,
        marker_color=[colors.get(n, "#b5cadd") for n in t.index],
        customdata=details,hovertemplate="%{y}<br>Index  %{x:.2f}<br>%{customdata}<extra></extra>"))
    base(fig, max(86, 7*max(map(len,t.index))+10), 4)
    fig.update_layout(bargap=.44)
    fig.update_yaxes(automargin=True, showgrid=False, ticks="outside", tickcolor="white")
    fig.update_xaxes(visible=False, range=[0, max(1,t.score.max())*1.22])
    return fig


def trends(d, colors):
    fig = base(go.Figure(), 31, 26)
    series = pd.DataFrame({decade: standings(g).score for decade,g in d.groupby("decade")})
    for i,(name,color) in enumerate(colors.items()):
        fig.add_scatter(x=[f"{y}s" for y in series.columns], y=series.loc[name], name=name,
                        mode="markers+lines", marker=dict(size=6.5, symbol=SYMBOLS[i]),
                        line=dict(width=2.1, color=color, dash=DASHES[i]),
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
            marker=dict(size=10 if highlighted else 7, opacity=1 if highlighted else .64,
                        symbol=[SYMBOLS[list(colors).index(n)] for n in g.index] if highlighted else "circle",
                        color=[colors.get(n,"#7d9eba") for n in g.index],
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
    return fig, (f"Mean ρ by edition  {rho:+.2f}" if rho is not None else "ρ unavailable")


def heatmap(table, picked):
    t = (table.loc[table.index.isin(picked)] if picked else table).head(8)
    values = t.drop(columns="score")
    fig = go.Figure(go.Heatmap(
        x=values.columns, y=values.index, z=values.to_numpy(),
        colorscale=SCALE, zmin=0, zmax=100, showscale=False,
        xgap=2, ygap=2, hoverongaps=False,
        hovertemplate="%{y} · %{x}<br>Index  %{z:.2f}<extra></extra>"))
    for name,row in values.iterrows():
        for event,value in row.dropna().items():
            fig.add_annotation(x=event, y=name, text=f"{value:.1f}", showarrow=False,
                               font=dict(size=12, color="#ffffff" if value >= 75 else "#102338"))
    base(fig, max(86, 7*max(map(len,t.index))+10), 6)
    fig.update_layout(margin_t=24)
    fig.update_yaxes(autorange="reversed",automargin=True,showgrid=False,
                     ticks="outside",tickcolor="white")
    fig.update_xaxes(side="top",showgrid=False)
    return fig
