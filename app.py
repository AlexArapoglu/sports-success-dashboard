"""Run with python app.py. Layout, filters and chart connections are here."""
import argparse
import webbrowser
from threading import Timer

from dash import Dash, Input, Output, State, ctx, dcc, html, no_update
from werkzeug.serving import make_server

import charts
from analysis import DATA, EVENTS, METRICS, ROOT, findings, score, standings

app = Dash(__name__, title="Sporting success", assets_folder=str(ROOT / "assets"),
           update_title=None, serve_locally=True)
QUESTIONS, TABLES = findings(with_tables=True)
NAMES = sorted(DATA.country.unique())
CONFIG = {"displayModeBar": False, "responsive": True, "scrollZoom": False,
          "topojsonURL": "/assets/"}
VIEWS = ["map", "ranking", "trend", "gdp", "population", "split"]


def panel(key, title, caption):
    return html.Section([
        html.Div([html.H2(title), html.Span(id=key+"-tag", className="tag")], className="heading"),
        html.Div(caption, className="caption", id=key+"-caption"),
        dcc.Graph(id=key, config=CONFIG, responsive=True, className="plot")
    ], className="panel")


def field(name, component):
    return html.Div([html.Label(name), component], className="field")


def dialog(name, title, content):
    return html.Dialog([html.Div([html.H2(title), html.Button("×", className="close",
        **{"aria-label":"Close"})], className="dialog-top"), *content], id=name)


def evidence(i):
    frame = TABLES[i]
    def fmt(x):
        return f"{x:g}" if isinstance(x,float) else str(x)
    return html.Details([html.Summary("Show figures"),
        html.Div(html.Table([
            html.Thead(html.Tr([html.Th(k) for k in frame.columns])),
            html.Tbody([html.Tr([html.Td(fmt(x)) for x in row])
                        for row in frame.itertuples(index=False,name=None)])
        ]),className="table-box")])


def methods():
    return [
        html.H3("What counts as success?"),
        html.P("Summer and Winter Olympics use medal points (3 for gold, 2 for silver, 1 for bronze), total medals or golds. Each team medal counts once. The men's World Cup always uses tournament progress."),
        html.P("World Cup points range from 1 for the opening round to 6 for the champion. The last 16 earn 2, the last eight 3, semi-finalists 4 and runners-up 5. The second group stage counts as 3 in 1974 and 1978, and 2 in 1982."),
        html.H3("The index and its limits"),
        html.P("In each edition, the leader gets 100 and other teams get their percentage of the leading result. We average across all scheduled editions of each competition in view, then give each competition equal weight. Missing appearances contribute no points to this cumulative comparison. A blank heatmap cell means no recorded appearance. A zero means the team appeared without scoring."),
        html.P("Historical delegations stay separate. The map uses present-day outlines and omits teams without matching shapes. Great Britain uses UK indicators. England, Wales, Scotland and Northern Ireland remain separate football teams. Tokyo uses its official 2020 edition year. Decades include only years in the selected range."),
        html.H3("Reading the scatterplots"),
        html.P("Each dot shows one team's mean appearance score and mean indicator across the same matched editions. GDP is in current US dollars. Both horizontal axes are logarithmic. Coloured dots highlight the comparison teams. The other dots remain as context."),
        html.P("ρ is the mean within-edition Spearman rank correlation for the selected period and competitions, rather than a fit to the averaged dots. Missing indicators are excluded. Results describe associations. No adjustment establishes cause and effect."),
        html.H3("Sources and credits"),
        html.P("Olympic event results and hosts, and World Cup matches and standings by piterfm on Kaggle. Adapted under CC BY-NC-SA 4.0. Population and GDP come from the World Bank via DataHub. The files are included locally."),
        html.Div([html.A(label, href=url, target="_blank", rel="noopener noreferrer")
                  for label,url in [
                      ("Olympics", "https://www.kaggle.com/datasets/piterfm/olympic-games-medals-19862018"),
                      ("World Cup", "https://www.kaggle.com/datasets/piterfm/fifa-football-world-cup"),
                      ("GDP", "https://datahub.io/core/gdp"), ("Population", "https://datahub.io/core/population"),
                      ("Licence", "https://creativecommons.org/licenses/by-nc-sa/4.0/")]],className="links")]


app.layout = html.Main([
    html.Header([
        html.Img(src="/assets/mark.svg", alt=""),
        html.Div([html.H1("Sporting success"), html.Div(id="scope",className="scope")]),
        html.Div([html.Button("How it works", id="show-methods"),
                  html.Button("Research findings ↗",id="show-findings",className="primary")],
                 className="actions")]),
    html.Div([
        field("Period", html.Div([html.Strong("1960 – 2022", id="period-label"),
            dcc.RangeSlider(1960,2022,1,value=[1960,2022],marks=None,allowCross=False,
                            id="period",tooltip={"placement":"bottom"})],className="years")),
        field("Competition", dcc.Dropdown(
            [{"label":label,"value":value} for value,label in zip(["All"]+EVENTS,
            ["All competitions","Summer Olympics","Winter Olympics","Men’s World Cup"])],
            "All",id="event",clearable=False,searchable=False)),
        field("Olympic scoring", dcc.Dropdown(METRICS,"points",id="metric",
                                              clearable=False,searchable=False)),
        field("Compare up to 6 teams", dcc.Dropdown(NAMES,[],multi=True,id="teams",
              placeholder="All teams", optionHeight=40)),
        html.Button("↺  Reset", id="reset")], className="filters"),
    html.Div([
        panel("map","World overview","Select countries · Present-day borders only"),
        panel("ranking","Team ranking","Select a bar · Hover for raw results"),
        panel("trend","Performance by decade",[]),
        panel("gdp","GDP and success","Mean score vs GDP in current USD · Log scale"),
        panel("population","Population and success","Mean score vs population · Log scale"),
        panel("split","Competition profile","Index by competition · Blank means no appearance"),
    ], className="grid"),
    html.Div([html.Span("Study finding",className="eyebrow"),
              html.Div(id="spotlight"), html.Button("‹",id="back",**{"aria-label":"Previous finding"}),
              html.Span(id="page"),html.Button("›",id="next",**{"aria-label":"Next finding"})],
             className="insight"),
    dialog("findings","Research findings",[
        html.P("Which countries are particularly successful in major sporting events?",className="question"),
        html.P("Full study · 1960–2022 · All three competitions · Medal points unless specified. These answers stay fixed while you explore the charts.",className="intro"),
        *[html.Article([html.H3(("Main question" if i==0 else f"{i:02}")+"   ·   "+q),
                        html.P(answer),html.Small(note),evidence(i)]) for i,(q,answer,note) in enumerate(QUESTIONS)]]),
    dialog("methods","How it works",methods())
])


@app.callback(Output("spotlight","children"), Output("page","children"),
              Input("next","n_clicks"),Input("back","n_clicks"))
def cycle(forward,back):
    i = ((forward or 0) - (back or 0)) % len(QUESTIONS)
    return QUESTIONS[i][1], f"{i+1} / {len(QUESTIONS)}"


@app.callback(Output("teams","value"),Output("period","value"),Output("event","value"),
              Output("metric","value"),Input("map","clickData"),Input("ranking","clickData"),
              Input("reset","n_clicks"),State("teams","value"),prevent_initial_call=True)
def choose(place,bar,_,teams):
    if ctx.triggered_id == "reset":
        return [], [1960,2022], "All", "points"
    click = place if ctx.triggered_id=="map" else bar
    if not click:
        return (no_update,)*4
    p = click["points"][0]
    name = p["text"] if ctx.triggered_id=="map" else p["y"]
    selected = list(teams or [])
    if name in selected:
        selected.remove(name)
    elif len(selected) < 6:
        selected.append(name)
    return selected, no_update, no_update, no_update


@app.callback(Output("teams","options"),Input("teams","value"))
def limit(teams):
    return [{"label":name,"value":name,"disabled":len(teams or [])>=6 and name not in teams}
            for name in NAMES]


@app.callback(*[Output(k,"figure") for k in VIEWS],
              *[Output(k+"-tag","children") for k in VIEWS],
              Output("trend-caption","children"),Output("period-label","children"),
              Output("scope","children"),Output("metric","disabled"),
              Input("period","value"),Input("event","value"),Input("metric","value"),
              Input("teams","value"))
def update(period,event,metric,teams):
    start,end = period
    d = DATA[DATA.year.between(start,end)]
    if event!="All":
        d = d[d.event == event]
    d = score(d,metric)
    period_text = f"{start} – {end}"
    editions = len(d[["year","event"]].drop_duplicates())
    scope = f"{editions} editions   ·   {d.country.nunique()} teams   ·   {start}–{end}"
    tail = [period_text,scope,event=="World Cup"]
    active = [n for n in teams or [] if n in set(d.country)]
    if d.empty or (teams and not active):
        msg = "No results for selected teams" if editions else "No editions in this period"
        return [charts.empty(msg) for _ in VIEWS]+[""]*6+["Try a wider selection"]+tail
    table = standings(d)
    names = active or list(table.head(3).index)
    colors = dict(zip(names,charts.PALETTE))
    key = [html.Span(n,style={"--color":c}) for n,c in colors.items()]
    if teams and len(active)<len(teams):
        key.append(html.Small(f"{len(teams)-len(active)} without results"))
    gdp,g_tag = charts.scatter(d,"gdp",colors)
    pop,p_tag = charts.scatter(d,"population",colors)
    return [charts.world(d,table,active),charts.ranking(d,table,active,colors),
            charts.trends(d,colors),gdp,pop,charts.heatmap(table,active),
            html.Span([0,html.I(),f"{table.score.max():.1f}"],className="scale"),
            "Index / 100","Index / 100",g_tag,p_tag,
            "Selected" if active else f"Top {min(8,len(table))}",key]+tail


def self_test():
    client = app.server.test_client()
    for path in ["/","/_dash-layout","/_dash-dependencies","/assets/world_110m.json",
                 "/assets/style.css","/assets/mark.svg","/assets/dialog.js"]:
        assert client.get(path).status_code == 200, path
    for event in ["All"]+EVENTS:
        results = update([1960,2022],event,"points",[])
        assert all(fig.to_json() and fig.data for fig in results[:6])
    print("Dashboard checks passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        server = make_server("127.0.0.1",args.port,app.server,threaded=True)
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Sporting success is running at {url}\nClose this window or press Ctrl+C to quit.",flush=True)
        if not args.no_browser:
            Timer(.5, webbrowser.open, args=[url]).start()
        server.serve_forever()
