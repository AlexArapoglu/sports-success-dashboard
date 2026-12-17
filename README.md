# Sporting success

**Which countries are particularly successful in major sporting events?**

TU Wien Visual Data Science group project. The dashboard compares 16 Summer Olympics, 17 Winter Olympics and 16 men's World Cups from 1960 to 2022. It runs locally in a browser. All results, scripts and map files needed to use it are bundled.

## Run the Windows version

Download the SportsDashboard ZIP from a successful [Windows build](https://github.com/AlexArapoglu/sports-success-dashboard/actions/workflows/windows.yml), extract it and open `SportsDashboard.exe`. Leave the console open while using the dashboard. If a browser does not open, copy the local address printed in the console. Close the console to stop the app.

## Run from source

Use Python 3.12. From the project folder on macOS, run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

On Windows use `py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1` in PowerShell, then the same two Python commands. The [prepared data and credits](data/README.md) are included. No Kaggle account or data preparation is needed to run the app.

## Give a short demo

1. Start with **All competitions**. Hover over the US bar to see the medals and World Cup results behind its score. Use **How it works** to explain the index.
2. Select Norway and Brazil in the team box. Compare their profiles and decade trends. Click another country on the map to add it. Reset to restore all teams.
3. Switch between Summer, Winter and World Cup. Compare the GDP and population correlations. A higher correlation indicates a stronger association, without establishing cause.
4. Open **Research findings**. Each answer has a **Show figures** table. The answers always refer to the full study, so the numbers stay consistent when experimenting with the chart filters.

| Question | Where to show the evidence |
| --- | --- |
| Overall success | Ranking and main results table |
| 1. Specialists and all-rounders | Competition profile and Norway vs Brazil |
| 2. Geographic change | Change the map period, then compare the regional shares in table 2 |
| 3. GDP and population adjustment | Table 3 compares the same matched teams before and after peer adjustment |
| 4. Host advantage | Table 4 compares hosts with their adjacent non-host appearances |
| 5. Consistency | Decade lines and top-ten ranks in table 5 |
| 6. Improvement and decline | Table 6 compares the 1960s with 2010–22 |
| 7. Scoring choices | Switch golds and total medals, then check Austria in table 7 |
| 8. Differences by competition | Both scatterplots and the three pairs of coefficients in table 8 |

## Change something during the exam

Activate the environment and run `python -c "from app import app; app.run(debug=True, dev_tools_ui=False)"`. Open the local address printed in the terminal. Save an edit to reload the dashboard. Use the source version for live edits. Rebuild the EXE only when packaging a new submission.

| Change | File and location |
| --- | --- |
| Medal values | [analysis.py](analysis.py) → `WEIGHTS`. Also update the explanation in `methods()` if making a permanent change. |
| Normalisation or competition weights | [analysis.py](analysis.py) → `score()` and `standings()` |
| GDP and population comparison | [analysis.py](analysis.py) → `context()` and `correlations()` |
| Questions and evidence | [analysis.py](analysis.py) → `findings()` |
| Chart type, labels or colours | [charts.py](charts.py) → one function per chart, colours at the top |
| Controls and chart connections | [app.py](app.py) → `app.layout` and `update()` |
| Panel sizing and spacing | [assets/style.css](assets/style.css) → `.grid` and `.panel` |
| Country mapping and World Cup stages | [prepare.py](prepare.py) → rerun preparation after editing |

## Check and build

Run `python -m unittest -v` and `python app.py --self-test`. For a browser check, install Playwright with `python -m pip install playwright` and run `python check_browser.py`. This uses installed Chrome on macOS or Edge and the built EXE on Windows.

GitHub Actions builds on Windows after changes to the code, assets, data or build configuration. For a local Windows build, install `pyinstaller==6.17.0` in the same environment and run `.\build.ps1`. The output is `dist/SportsDashboard.zip` with a single executable inside.
