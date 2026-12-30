# California's Food Insecurity

**Live dashboard:** https://www.complexitygroup.org/dashboard-california-food-insecurity/

## Overview

This dashboard shows what has changed since 2019 in five factors behind food insecurity, for California and each of its 58 counties: rent burden, poverty, unemployment, CalFresh reach, and food cost compared with income. It also shows food insecurity among low-income adults statewide, and grocery prices by area. A separate section shows how many adults did not have enough to eat in 2024, by severity, race, and age.

It describes what has happened. It does not forecast, and nothing in it shows that any factor caused a change in food insecurity.

## Files

| File | Contents |
|---|---|
| `index.html`, `app.js`, `styles.css` | The dashboard page. No outside libraries. The Newsreader and Manrope typefaces are built in ([SIL Open Font License 1.1](https://openfontlicense.org)). |
| `data/` | The figures that the page reads, and the county outlines for the map. `food_insufficiency.csv` and `by_group.csv` are saved copies of the Google Sheet described below |
| `source/` | Tables extracted from the original sources, which the scripts turn into the figures |
| `scripts/` | Downloads the sources, fits the model, and writes the figures |
| `sometimes_not_enough_graph.html`, `often_not_enough_graph.html`, `stacked_graph.html`, `piechart.html` | The original charts, made for embedding in another site. They use Chart.js 4.4.1 |
| `team/` | Images of the development team |
| `CITATION.cff` | Citation details |
| `LICENSE` | GNU General Public License v3.0 |

To see the page on your computer, run `python3 -m http.server` in this folder and open http://localhost:8000. A link can open the page on one county or factor, for example `?county=Fresno&factor=poverty`.

## How the figures are calculated

- **Rent burden and poverty.** American Community Survey tables B25070 and B17001, one-year estimates for 2005 to 2025 without 2020, and five-year estimates for the 16 small counties without a yearly survey. A Bayesian model separates real change from survey noise, with yearly shocks shared across counties.
- **Unemployment.** Official rates, not seasonally adjusted, averaged over the year. October 2025 was never published.
- **CalFresh reach.** People who receive CalFresh per 100 residents below 200% of the federal poverty level (table C17002). February 2019 is left out.
- **Food cost compared with income.** The rise in the food-at-home price index, divided by the rise in the income that marks the top of the lowest-earning fifth of households (table B19080). Prices are the average of September and November. Ten counties use the index of their own metro area, and the others use the West region.
- **Food insecurity.** The share of adults below 200% of the federal poverty level who could not afford enough food. California Health Interview Survey, typed from the pages listed in `data/chis.csv`.
- **Adults without enough to eat, 2024.** US Census Bureau, Household Pulse Survey, 2024, cycles 1 to 9, Food Table 1, California. It counts adults aged 18 and over whose household sometimes or often did not have enough to eat in the past seven days. This is not comparable with the California Health Interview Survey, which asks a different question. The page reads a published Google Sheet and follows its changes. If the sheet cannot be reached, it uses the copies saved on December 26, 2026. The sheet lists the first period as ending February 24, 2024; the Census Bureau's date is February 5, and the page uses that.

| Factor | A change counts as worsened or improved when it is |
|---|---|
| Rent burden | at least 80% likely to be real, and at least 1 point |
| Poverty | at least 80% likely to be real, and at least 0.5 points |
| Unemployment | at least 0.5 points (the source gives no margin of error) |
| CalFresh reach | at least 80% likely to be real, and at least 2 people per 100 |
| Food cost compared with income | at least 80% likely to be real, and at least 2% |

In `data/county_tracker.csv`, `unclear` is what the page calls “No clear change”.

## Updating the data

```
pip install pandas numpy pymc nutpie arviz xlrd openpyxl
mkdir -p raw out && cp -r source/cpi raw/
bash scripts/01_download.sh raw
python3 -I scripts/02_build.py raw source
python3 -I scripts/08_factors.py raw source
python3 -I scripts/12_official_unemployment.py raw source
python3 -I scripts/15_calfresh_build.py raw source
for f in rent_burden poverty unemployment; do python3 scripts/11_status.py $f source out; done
python3 scripts/14_status_official.py source out
python3 -I scripts/18_calfresh_status.py source out
python3 -I scripts/19_food_affordability.py raw source out
python3 -I scripts/20_tracker.py source out
python3 -I scripts/21_page_data.py out source data
```

The years are written into the scripts, so change them when new data come out. Some price index values are typed into `19_food_affordability.py`. The headline, the figures, and the charts follow the data. The notes, the dates in the text, and the line at the end of Data are fixed text, so check that they are still true.

The files that `11_status.py` and `14_status_official.py` write to `out/` also hold ranges for future years. In tests on past years, the unemployment ranges were wrong too often and the others could not reliably predict direction. Do not publish them.

## Sources

- US Census Bureau, [American Community Survey](https://www.census.gov/programs-surveys/acs), and 2023 county boundaries
- California Employment Development Department, Local Area Unemployment Statistics, from [data.ca.gov](https://data.ca.gov/)
- California Department of Social Services, [CalFresh data dashboard](https://www.cdss.ca.gov/)
- US Bureau of Labor Statistics, [Consumer Price Index](https://www.bls.gov/cpi/), food at home, in part through FRED
- US Census Bureau, [Household Pulse Survey](https://www.census.gov/programs-surveys/household-pulse-survey/data/tables.2024.html), 2024
- UCLA Center for Health Policy Research, [California Health Interview Survey](https://healthpolicy.ucla.edu/our-work/food-insecurity)

## Dashboard Development Team

**Principal Investigator:** [Dr. Garry Sotnik](https://www.linkedin.com/in/garry-sotnik/)

**Developer:** [Sedin Basic](https://www.linkedin.com/in/sedinbasic/)

**AI Model:** [Opus 5.6](https://www.anthropic.com/) (Claude, made by Anthropic)

## How to cite

> Complexity Group. (2026). *California's Food Insecurity* [Interactive dashboard]. https://www.complexitygroup.org/dashboard-california-food-insecurity/

## Research methods disclosure

During the preparation of this page, Complexity Group used Claude (Claude Opus 5.6, Anthropic) to assist with choosing and processing the data, building and testing the statistical model, designing the page layout and charts, writing the code, and drafting the explanatory text. After using this tool, Complexity Group reviewed, edited, and validated all code and outputs and takes full responsibility for the final product.

## License

GNU General Public License v3.0 only (SPDX: `GPL-3.0-only`). See `LICENSE`. The license does not cover the source data, the team photos, the Claude logo (a trademark of Anthropic) or the built-in typefaces, which remain under their own terms.
