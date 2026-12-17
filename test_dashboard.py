import unittest

import pandas as pd
from analysis import DATA, EDITION, EVENTS, METRICS, context, findings, hosts, score, standings


class StudyTests(unittest.TestCase):
    def test_scope_and_keys(self):
        self.assertEqual((DATA.year.min(), DATA.year.max()), (1960, 2022))
        self.assertEqual(DATA.groupby("event").year.nunique().to_dict(),
                         {"Summer":16, "Winter":17, "World Cup":16})
        self.assertFalse(DATA.duplicated(EDITION + ["code"]).any())
        self.assertEqual(DATA.groupby(EDITION).host.sum().min(), 1)
        self.assertEqual(DATA.host.sum(), 50)
        self.assertEqual(set(DATA.query("year == 2002 and host and event == 'World Cup'").code),
                         {"KOR", "JPN"})

    def test_results(self):
        d = score(DATA)
        self.assertEqual(d.query("year == 2020 and code == 'USA'").medals.item(), 113)
        self.assertEqual(d.query("year == 2022 and code == 'NOR' and event == 'Winter'").medals.item(), 37)
        self.assertEqual(d.query("year == 2022 and stage == 6").country.item(), "Argentina")
        self.assertTrue(d.query("stage == 6").groupby("year").size().eq(1).all())
        self.assertEqual(d.query("stage == 6").shape[0], 16)
        self.assertTrue(d.query("code == 'URS'").gdp.isna().all())
        self.assertTrue(d.query("code == 'ENG'").population.isna().all())

    def test_medal_source_and_ties(self):
        self.assertEqual(DATA[["gold","silver","bronze"]].sum().tolist(),[4977,4957,5413])
        self.assertEqual(DATA.query("year == 2020 and code == 'BRA'").gold.item(),7)
        self.assertEqual(DATA.query("year == 1992 and code == 'KOR' and event == 'Summer'").bronze.item(),12)
        self.assertEqual(DATA.query("year == 2012 and code == 'USA'").gold.item(),47)

    def test_correlations(self):
        from analysis import correlations
        # The two editions have opposite rankings and unequal sample sizes.
        g = pd.DataFrame({"year":[2000]*5 + [2004]*6, "event":"Summer",
                          "gdp":[1,2,2,4,5,1,2,3,4,5,6],
                          "score":[1,2,2,4,5,6,5,4,3,2,1]})
        self.assertAlmostEqual(correlations(g,"gdp"),0)
        self.assertIsNone(correlations(g.head(4),"gdp"))
        self.assertAlmostEqual(correlations(score(DATA),"gdp"),.47059,places=5)
        self.assertAlmostEqual(correlations(score(DATA),"population"),.29319,places=5)

    def test_scoring(self):
        for metric in METRICS:
            d = score(DATA, metric)
            self.assertTrue(d.groupby(EDITION).score.max().eq(100).all())
            self.assertTrue(d.score.between(0,100).all())
            self.assertEqual(standings(d.query("event == 'World Cup'")).index[0], "Brazil")
        toy = pd.DataFrame({"country":["A","B","B","A"],"year":[1960,1960,1964,1962],
                            "event":["Summer","Summer","Summer","World Cup"],"score":[100,0,100,100]})
        table = standings(toy)
        self.assertEqual(table.at["A","score"],75)
        self.assertEqual(table.at["B","score"],25)
        self.assertTrue(pd.isna(table.at["B","World Cup"]))

    def test_questions(self):
        d = score(DATA)
        answers, figures = findings(with_tables=True)
        self.assertEqual(len(answers), 9)
        self.assertEqual(len(figures), 9)
        self.assertIn("2000s", answers[5][1])
        self.assertEqual(figures[5].set_index("Team").at["Australia","2000s"],10)
        self.assertEqual(standings(d).index[0], "United States")
        self.assertEqual(len(hosts(d)),47)
        self.assertGreater(len(context(d).query("n >= 12 and residual > 0")),0)
        self.assertNotIn("Soviet Union", context(d).index)

    def test_views(self):
        from app import update
        for period, event, teams in [
            ([1960,2022], "All", []), ([2022,2022],"Winter",["Norway"]),
            ([1960,1961],"World Cup",[]), ([2011,2011],"All",[]),
            ([1998,2022],"Summer",["Soviet Union"]), ([1960,2022],"All",["England","Austria"])]:
            output = update(period,event,"gold",teams)
            self.assertEqual(len(output),16)
            for fig in output[:6]:
                self.assertTrue(fig.to_json())


if __name__ == "__main__":
    unittest.main()
