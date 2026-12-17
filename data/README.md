# Country results

One row per team and edition. The prepared table is shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Use for non-commercial purposes with attribution and share adaptations under the same terms.

- [Olympic Summer & Winter Games](https://www.kaggle.com/datasets/piterfm/olympic-games-medals-19862018) by piterfm, CC BY-NC-SA 4.0. Olympic results identify recorded appearances and the host file supplies edition details. The medal table supplies awards for 1960–2022, including podiums missing from the results table. Team members sharing one event, delegation, team name and medal count once. Distinct teams and tied individual winners are retained. Later reallocations may differ from this snapshot.
- [Football – FIFA World Cup](https://www.kaggle.com/datasets/piterfm/fifa-football-world-cup) by piterfm, CC BY-NC-SA 4.0. Matches and tournament summaries, 1962–2022. Highest round reached, with champions identified from the summary.
- [GDP](https://datahub.io/core/gdp) and [population](https://datahub.io/core/population) from the World Bank via DataHub. Current US dollars and total residents, joined by country code and official edition year. Missing values are blank.
- [Plotly world map](https://cdn.plot.ly/world_110m.json) cached for offline use. The map uses present-day outlines. Some small and historical delegations have no polygon.

Changes include filtering, grouping, harmonising team identifiers and adding regions and host flags. The historical team names follow the source delegations, with separate codes for the 1960 and 1964 United Team of Germany, East and West Germany, and reunified Germany. The former Soviet Union and mixed teams are grouped separately in regional comparisons. Russia is counted in Europe. The UK provides Olympic context for Great Britain, but no UK totals are assigned to individual football nations.

Rebuild with Python 3.12 and the packages in requirements.txt plus pycountry==26.2.16 and pycountry-convert==0.7.2. Run `python prepare.py` from the project directory. It caches the four downloads in the ignored raw folder. Source updates can change results. The app uses the committed snapshot and requires no download.
