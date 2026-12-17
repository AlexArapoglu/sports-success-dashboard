"""All scoring and study questions live here. Charts only read these results."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = pd.read_csv(ROOT / "data/results.csv")
EVENTS = ["Summer", "Winter", "World Cup"]
WEIGHTS = {"gold": 3, "silver": 2, "bronze": 1}
METRICS = {"points": "Medal points", "medals": "Total medals", "gold": "Gold medals"}
EDITION = ["event", "year"]


def score(data, metric="points"):
    d = data.copy()
    d["medals"] = d[list(WEIGHTS)].sum(axis=1, min_count=1)
    d["points"] = sum(d[m] * w for m, w in WEIGHTS.items())
    d["raw"] = d.stage.fillna(d[metric])
    d["score"] = 100 * d.raw / d.groupby(EDITION).raw.transform("max")
    d["decade"] = d.year // 10 * 10
    return d


def standings(d, by="country"):
    """Average over scheduled editions, then weight each competition equally."""
    counts = d.groupby("event").year.nunique()
    split = d.groupby([by, "event"]).score.sum().unstack().div(counts)
    split = split.reindex(columns=[e for e in EVENTS if e in counts])
    split["score"] = split.fillna(0).mean(axis=1)
    return split.sort_values("score", ascending=False, kind="stable")


def context(d):
    """Compare each team with its five closest economic and population peers."""
    rows = []
    for _, g in d.dropna(subset=["population", "gdp"]).groupby(EDITION):
        if len(g) < 6:
            continue
        x = np.log(g[["population", "gdp"]].to_numpy())
        distance = ((x[:, None] - x) ** 2).sum(axis=2)
        np.fill_diagonal(distance, np.inf)
        neighbors = distance.argsort(axis=1)[:, :5]
        benchmark = g.score.to_numpy()[neighbors].mean(axis=1)
        rows.append(g.assign(residual=g.score - benchmark))
    if not rows:
        return pd.DataFrame(columns=["score", "residual", "n"])
    matched = pd.concat(rows)
    return matched.groupby("country").agg(score=("score", "mean"),
                                         residual=("residual", "mean"), n=("score", "size"))


def correlations(d, field):
    values = []
    for _, group in d.groupby(EDITION):
        pairs = group[[field, "score"]].dropna()
        if len(pairs) >= 5 and pairs.score.nunique() > 1:
            values.append(pairs.rank().corr().iloc[0, 1])
    return np.mean(values) if values else None


def hosts(d):
    comparisons = []
    for (_, event), group in d.groupby(["country", "event"]):
        years = sorted(d.loc[d.event == event, "year"].unique())
        for h in group[group.host].itertuples():
            neighbors = [y for y in years if abs(years.index(y) - years.index(h.year)) == 1]
            away = group[group.year.isin(neighbors) & ~group.host]
            if len(away):
                comparisons.append((h.country, event, h.year, h.score - away.score.mean()))
    return pd.DataFrame(comparisons, columns=["country", "event", "year", "difference"])


def rank(s):
    return s.rank(ascending=False, method="min").astype(int)


def findings(with_tables=False):
    """Full-study answers are independent of exploratory chart filters."""
    d = score(DATA)
    table = standings(d)
    top = table.score.head(3)
    adjusted = context(d).query("n >= 12")
    before, after = rank(adjusted.score), rank(adjusted.residual)
    winner = after.idxmin()
    leaders = ", ".join(f"{n} ({v:.1f})" for n, v in top.items())
    answers = [("Who leads overall?",
        f"{leaders} lead the combined index out of 100. The {winner} also leads after comparison with peers by GDP and population.",
        f"The index gives each competition one third of the weight. The adjusted comparison uses {len(adjusted)} teams with at least 12 matched appearances. See question 3 for the change in rank.")]

    ranks = table[EVENTS].where(table[EVENTS] > 0).rank(ascending=False, method="min")
    broad = ranks.max(axis=1, skipna=False).idxmin()
    complete = table[EVENTS].dropna()
    leaders_by_event = complete.idxmax()
    specialists = leaders_by_event[["Winter","World Cup"]]
    concentration = complete.div(complete.sum(axis=1),axis=0) * 100
    examples = [f"{name} earns {concentration.at[name,e]:.0f}% of its points in {e}"
                for e,name in specialists.items()]
    answers.append(("Who excels across competitions, and who specialises?",
        f"{broad} ranks " + ", ".join(f"#{int(ranks.loc[broad, e])} in {e}" for e in EVENTS)
        + ". " + ". ".join(examples) + ".",
        "We compare teams that appeared in all three competitions. The all-round leader has the best of the teams’ lowest ranks. The Winter and World Cup leaders illustrate how success can concentrate in one competition."))

    early, late = d[d.year <= 1969], d[d.year >= 2010]
    def shares(g):
        s = standings(g, "region").score
        return s / s.sum() * 100
    a, b = shares(early), shares(late)
    change = b.subtract(a, fill_value=0)
    up = change.idxmax()
    down = change.drop("Mixed / transcontinental").idxmin()
    answers.append(("Where has sporting success shifted?",
        f"{up} gained the most share, from {a.get(up,0):.1f}% to {b.get(up,0):.1f}%. {down} fell from {a.get(down,0):.1f}% to {b.get(down,0):.1f}%.",
        "Shares compare the 1960s with 2010–22. Each region receives its teams’ combined index points. Mixed and transcontinental delegations, including the Soviet Union, form a separate group. Changing borders affect this comparison."))

    move = before - after
    rise, fall = move.idxmax(), move.idxmin()
    answers.append(("How do GDP and population change the ranking?",
        f"The {winner} moves from #{before[winner]} to #1. {rise} rises from #{before[rise]} to #{after[rise]}, while {fall} drops from #{before[fall]} to #{after[fall]}.",
        f"Both rankings use the same {int(adjusted.n.sum()):,} appearances by {len(adjusted)} teams with at least 12 matches to both indicators. We compare average appearance score with average points above the five closest teams in the same edition by distance in log GDP and log population. The five nearest teams may still be very different. This measures association, not causation."))

    h = hosts(d)
    answers.append(("Do hosts perform better at home?",
        f"Hosts scored higher in {(h.difference > 0).sum()} of {len(h)} comparable cases. Their average difference was {h.difference.mean():+.1f} index points.",
        "We compare each host with its own average at the immediately preceding and following editions of that competition, using available non-host appearances. Co-hosts count separately. Hosting is not randomly assigned, so the difference cannot establish a causal effect."))

    decades = pd.concat({k: standings(g).score for k, g in d.groupby("decade")}, axis=1)
    hits = (decades.rank(method="min", ascending=False) <= 10).sum(axis=1)
    enduring = ", ".join(hits[hits == hits.max()].index[:3])
    brief = decades.loc[(hits == 1) & (decades.count(axis=1) >= 4)].max(axis=1).idxmax()
    peak = decades.rank(method="min", ascending=False).loc[brief].idxmin()
    answers.append(("Which teams stayed near the top?",
        f"The {enduring} made the top ten in {hits.max()} of {len(decades.columns)} decades. {brief} reached the top ten only in the {peak}s.",
        "Each decade has its own combined ranking. The 2020s include only 2020–22. We chose the strongest single-decade peak among teams appearing in at least four decades. The table shows ranks."))

    first, last = standings(early).score, standings(late).score
    delta = (last - first).dropna()
    gain, loss = delta.idxmax(), delta.idxmin()
    answers.append(("Who improved or declined most since 1960?",
        f"{gain} gained {delta[gain]:.1f} points ({first[gain]:.1f} to {last[gain]:.1f}). {loss} lost {abs(delta[loss]):.1f} points ({first[loss]:.1f} to {last[loss]:.1f}).",
        "We compare 1960–69 with 2010–22, restricting the comparison to team identities recorded in both periods. Each period is scored independently to account for different numbers of editions."))

    gold, medals = [standings(score(DATA, m)).score for m in ["gold", "medals"]]
    diff = rank(gold) - rank(medals)
    example = diff.loc[medals.head(15).index].abs().idxmax()
    wc = table["World Cup"].idxmax()
    answers.append(("Does the scoring rule matter?",
        f"{example} ranks #{rank(gold)[example]} counting golds and #{rank(medals)[example]} counting all medals. {wc} leads on World Cup progress and ranks #{rank(table.score)[wc]} overall.",
        "Both medal comparisons keep World Cup progress unchanged. The example shows the largest rank shift among the top 15 by the all-medal rule. Tied teams share a rank."))

    pairs = {e: [correlations(g, f) for f in ["gdp","population"]] for e,g in d.groupby("event")}
    strongest = max(pairs, key=lambda e:pairs[e][0])
    answers.append(("How does the national context differ by competition?",
        f"GDP has its strongest rank association in {strongest}. Mean correlations for GDP and population respectively are "
        + " · ".join(f"{e} {pairs[e][0]:+.2f} / {pairs[e][1]:+.2f}" for e in EVENTS) + ".",
        "We rank matched teams within each edition, compute Spearman correlations, then average the coefficients within each competition. Values closer to +1 indicate a stronger positive relationship. The World Cup sample covers only teams that qualified for the tournament."))
    if not with_tables:
        return answers

    # Short evidence tables for the presentation. Each uses the same figures as the answer.
    def display(frame, label="Team"):
        return frame.rename_axis(label).reset_index().round(2).fillna("—")

    comparison = pd.DataFrame({"Before": before, "After": after, "Above peers": adjusted.residual,
                               "Appearances": adjusted.n}).sort_values("After")
    focus = list(dict.fromkeys([*comparison.head(8).index, rise, fall]))
    changes = pd.DataFrame({"1960s":first,"2010–22":last,"Change":delta}).dropna().sort_values("Change")
    medals_table = pd.DataFrame({"Gold":rank(gold), "All medals":rank(medals),
                                 "Weighted":rank(table.score), "Cup only":rank(table["World Cup"].fillna(0)).where(table["World Cup"].notna())})
    host_table = h.groupby("event").agg(Cases=("year","size"),
        Higher=("difference",lambda s:int((s>0).sum())), Difference=("difference","mean"))
    decade_ranks = decades.rank(method="min",ascending=False)
    peak_names = list(dict.fromkeys([*hits.nlargest(7).index,brief]))
    peak_table = decade_ranks.loc[peak_names].rename(columns=lambda k:str(k)+"s")
    return answers, [
        display(table.head(12).rename(columns={"score":"Combined"})),
        display(complete.loc[[broad,*specialists.values]]),
        display(pd.DataFrame({"1960s %":a,"2010–22 %":b,"Change (pp)":change}),"Region"),
        display(comparison.loc[focus]),
        display(host_table,"Competition"),
        display(peak_table),
        display(pd.concat([changes.tail(5).iloc[::-1],changes.head(5)])),
        display(medals_table.loc[medals.head(15).index]),
        display(pd.DataFrame.from_dict(pairs,orient="index",columns=["GDP ρ","Population ρ"]),"Competition")
    ]
