"""Rebuild the small offline table. Only this script needs the original files."""
from pathlib import Path
from zipfile import ZipFile
from urllib.request import urlretrieve

import pandas as pd
import pycountry
import pycountry_convert as geo

ROOT = Path(__file__).parent
RAW = ROOT / "raw"
URLS = {
    "olympics.zip": "https://www.kaggle.com/api/v1/datasets/download/piterfm/olympic-games-medals-19862018",
    "fifa.zip": "https://www.kaggle.com/api/v1/datasets/download/piterfm/fifa-football-world-cup",
    "gdp.csv": "https://datahub.io/core/gdp/_r/-/data/gdp.csv",
    "population.csv": "https://datahub.io/core/population/_r/-/data/population.csv"
}
# Codes without an unambiguous contemporary counterpart are never joined to GDP.
SPECIAL = {
    "FRG": "West Germany", "GDR": "East Germany", "EUA": "United Team of Germany",
    "URS": "Soviet Union", "TCH": "Czechoslovakia", "YUG": "Yugoslavia",
    "SCG": "Serbia and Montenegro", "EUN": "Unified Team", "ROC": "ROC",
    "OAR": "Olympic Athletes from Russia", "ENG": "England", "SCT": "Scotland",
    "WLS": "Wales", "NIR": "Northern Ireland", "UAR": "United Arab Republic",
    "YAR": "North Yemen", "SVN_OLD": "South Vietnam", "WIF": "West Indies Federation",
    "MAL": "Malaya", "RHO": "Rhodesia", "YMD": "South Yemen", "AHO": "Netherlands Antilles",
    "IOA": "Independent Olympic Athletes", "EOR": "Refugee Olympic Team",
    "XXB": "Refugee Olympic Athletes", "COR": "Unified Korea",
}
LABELS = {**SPECIAL, "USA": "United States", "CHN": "China", "KOR": "South Korea",
          "PRK": "North Korea", "RUS": "Russia", "GBR": "Great Britain", "IRN": "Iran",
          "TWN": "Chinese Taipei", "CZE": "Czechia", "TUR": "Türkiye", "XKX": "Kosovo",
          "COD": "DR Congo", "LAO": "Laos", "TZA": "Tanzania", "BOL": "Bolivia",
          "VEN": "Venezuela", "MDA": "Moldova", "VNM": "Vietnam", "SYR": "Syria"}
FIFA = {"China PR": "CHN", "Czech Republic": "CZE", "Germany DR": "GDR",
        "Korea Republic": "KOR", "Korea DPR": "PRK", "IR Iran": "IRN",
        "Republic of Ireland": "IRL", "FR Yugoslavia": "SCG", "Zaire": "COD",
        **{v: k for k, v in LABELS.items()}}
REGIONS = {"EU": "Europe", "AS": "Asia", "AF": "Africa", "NA": "North America",
           "SA": "South America", "OC": "Oceania"}


def team(label):
    if label in FIFA:
        return FIFA[label]
    return pycountry.countries.lookup(label).alpha_3


def region(code):
    if code in "FRG GDR EUA TCH YUG SCG ENG SCT WLS NIR XKX RUS ROC OAR".split():
        return "Europe"
    if code in "URS EUN IOA EOR XXB".split():
        return "Mixed / transcontinental"
    if code in "AHO WIF".split():
        return "North America"
    if code in "UAR RHO".split():
        return "Africa"
    if code in "YAR YMD SVN_OLD MAL COR TLS".split():
        return "Asia"
    alpha2 = pycountry.countries.get(alpha_3=code).alpha_2
    return REGIONS[geo.country_alpha2_to_continent_code(alpha2)]


def olympics():
    with ZipFile(RAW / "olympics.zip") as z:
        games = pd.read_csv(z.open("olympic_hosts.csv"))
        results = pd.read_csv(z.open("olympic_results.csv"), keep_default_na=False)
        medals = pd.read_csv(z.open("olympic_medals.csv"), keep_default_na=False)
    games = games[games.game_year.between(1960, 2022)]
    r = results.merge(games, left_on="slug_game", right_on="game_slug", validate="m:1")
    # Results identify appearances. The medal table also covers events omitted
    # from results, including the men's surfing podium at Tokyo 2020.
    medals = medals[medals.slug_game.isin(games.game_slug)]
    team_key = ["slug_game","discipline_title","event_title","event_gender",
                "country_3_letter_code","participant_title","medal_type"]
    teams = medals[medals.participant_type == "GameTeam"]
    individuals = medals[medals.participant_type == "Athlete"]
    assert teams.participant_title.ne("").all() and len(teams)+len(individuals)==len(medals)
    # Pairs can have two athlete rows. Distinct teams and individual ties count separately.
    awards = pd.concat([individuals, teams.drop_duplicates(team_key)])
    keys = ["slug_game","country_3_letter_code"]
    counts = awards.groupby(keys + ["medal_type"]).size().unstack(fill_value=0)
    assert counts.index.isin(r.set_index(keys).index).all()
    r = r.sort_values("country_code",ascending=False).drop_duplicates(keys)
    r = r.join(counts,on=keys,validate="1:1")

    codes = {}
    for row in r.drop_duplicates("country_3_letter_code").itertuples():
        ioc = row.country_3_letter_code
        iso = pycountry.countries.get(alpha_2=row.country_code)
        codes[ioc] = ioc if ioc in SPECIAL else iso.alpha_3 if iso else ioc
    codes.update(KOS="XKX", VNM="SVN_OLD", COD="COD", LBN="LBN")
    r["code"] = r.country_3_letter_code.map(codes)
    r.loc[(r.code == "DEU") & (r.game_year <= 1964), "code"] = "EUA"
    hosts = {"USSR": "URS", "Federal Republic of Germany": "FRG",
             "Russian Federation": "RUS", "Republic of Korea": "KOR"}
    r["host"] = r.game_location.map({s: hosts[s] if s in hosts else team(s)
                                      for s in games.game_location}) == r.code
    for medal in ["gold", "silver", "bronze"]:
        r[medal] = r[medal.upper()].fillna(0).astype(int)
    assert r[["gold","silver","bronze"]].sum().sum() == len(awards)
    return (r.rename(columns={"game_year": "year", "game_season": "event"})
            .groupby(["year", "event", "code", "host"], as_index=False)
            [["gold", "silver", "bronze"]].sum())


def football():
    with ZipFile(RAW / "fifa.zip") as z:
        cups = pd.read_csv(z.open("world_cup.csv"))
        matches = pd.read_csv(z.open("matches_1930_2022.csv"))
    points = {"First round": 1, "Group stage": 1, "First group stage": 1,
              "Round of 16": 2, "Second group stage": 2, "Second round": 3,
              "Quarter-finals": 3, "Semi-finals": 4, "Third-place match": 4, "Final": 5}
    rows = []
    for cup in cups[cups.Year.between(1960, 2022)].itertuples():
        hosts = {"FRG"} if cup.Year == 1974 else set(map(team, cup.Host.split(", ")))
        stages = {}
        for match in matches[matches.Year == cup.Year].itertuples():
            for side in [match.home_team, match.away_team]:
                stages[side] = max(stages.get(side, 0), points[match.Round])
        assert len(stages) == cup.Teams and stages[cup.Champion] == 5
        stages[cup.Champion] = 6
        for side, stage in stages.items():
            code = team(side)
            rows.append(dict(year=cup.Year, event="World Cup", code=code,
                             host=code in hosts, stage=stage))
    return pd.DataFrame(rows)


def prepare():
    RAW.mkdir(exist_ok=True)
    for name, url in URLS.items():
        if not (RAW / name).exists():
            urlretrieve(url, RAW / name)
    df = pd.concat([olympics(), football()], ignore_index=True)
    for field in ["gdp", "population"]:
        ctx = pd.read_csv(RAW / f"{field}.csv", keep_default_na=False)
        ctx.columns = ["name", "code", "year", field]
        ctx = ctx[~ctx.code.isin(SPECIAL)]
        df = df.merge(ctx.drop(columns="name"), on=["code", "year"], how="left", validate="m:1")
    names = {c: LABELS[c] if c in LABELS else pycountry.countries.get(alpha_3=c).name
             for c in df.code.unique()}
    df["country"] = df.code.map(names)
    df["region"] = df.code.map({c: region(c) for c in names})
    assert not df.duplicated(["year", "event", "code"]).any()
    assert df.host.sum() == 50
    df.sort_values(["year", "event", "code"]).to_csv(ROOT / "data/results.csv", index=False)


if __name__ == "__main__":
    prepare()
