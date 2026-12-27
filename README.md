# Food Insufficiency Trends Dashboard

**Live dashboard:** https://complexity-group.github.io/dashboard-california-food-insecurity/

## Overview

This dashboard visualizes trends in food insufficiency over time using three interactive charts. The data is displayed in millions of people and highlights how many individuals reported having sometimes not enough food, often not enough food, and the combined total of both categories.

The visualizations help identify changes in food insecurity levels and provide insight into long-term trends.

## Charts Included
### 1. Sometimes Not Enough Food

This chart displays the number of people (in millions) who reported sometimes not having enough food to eat.

#### Features:
- Monthly trend visualization
- Area chart representation
- Trend line overlay for easier pattern analysis
- Year labels for multi-year comparison
- Responsive design for desktop and mobile viewing

#### Purpose:
To track moderate levels of food insecurity and observe how conditions change over time.

### 2. Often Not Enough Food

This chart displays the number of people (in millions) who reported often not having enough food to eat.

#### Features:
- Monthly trend visualization
- Area chart representation
- Trend line overlay
- Year grouping for easier historical comparison
- Mobile-friendly responsive layout

#### Purpose:
To highlight severe food insecurity and identify periods where food access challenges become more significant.

### 3. Combined Food Insufficiency

#### This stacked area chart combines both categories:
- Sometimes Not Enough Food
- Often Not Enough Food

#### Features:
- Stacked area visualization
- Displays total food insufficiency levels
- Allows comparison between moderate and severe food insecurity
- Monthly and yearly trend tracking
- Responsive design for multiple screen sizes

#### Purpose:
To provide a complete picture of food insufficiency by showing the total population affected and the relative contribution of each category.

### Data Source
The dashboard retrieves data from a published Google Sheets CSV file and automatically updates when the underlying spreadsheet is modified.

Data values are measured in millions of persons.

The figures come from the US Census Bureau's [Household Pulse Survey](https://www.census.gov/programs-surveys/household-pulse-survey/data/tables.2024.html), 2024, cycles 1 to 9, Food Table 1, California. They count adults aged 18 and over whose household sometimes or often did not have enough to eat in the past seven days. The sheet lists the first period as ending February 24, 2024; the Census Bureau's date is February 5, and the page uses that.

If the sheet cannot be reached, the page uses the copies in `data/`, saved on December 26, 2026.

### Files

| File | Contents |
|---|---|
| `index.html`, `app.js`, `styles.css` | The dashboard page. No outside libraries. The Newsreader and Manrope typefaces are built in ([SIL Open Font License 1.1](https://openfontlicense.org)). |
| `data/` | Saved copies of the two data tables |
| `sometimes_not_enough_graph.html`, `often_not_enough_graph.html`, `stacked_graph.html`, `piechart.html` | The original charts, made for embedding in another site |
| `team/` | Photos of the development team, shown on the live page |
| `CITATION.cff` | Citation details |
| `LICENSE` | GNU General Public License v3.0 |

### Key Insights
- Food insufficiency can be examined through both moderate ("sometimes") and severe ("often") categories.
- Trend lines help identify long-term patterns beyond month-to-month fluctuations.
- The stacked visualization provides a comprehensive view of the total population experiencing food insecurity.
- Comparing all three charts together allows users to better understand shifts in the severity and prevalence of food insufficiency over time.

### Technologies Used
- HTML5
- CSS3
- JavaScript
- Chart.js 4.4.1 (original embedded charts only)
- Google Sheets CSV Data Source

### Accessibility & Responsiveness
The dashboard is designed to:
- Work on desktop and mobile devices
- Maintain readability across screen sizes
- Display consistent labeling and year markers
- Present data in a clear and visually accessible format

This dashboard serves as a tool for monitoring food insecurity trends and supporting data-driven discussions around hunger and food access.

## Dashboard Development Team

**Principal Investigator:** [Dr. Garry Sotnik](https://www.linkedin.com/in/garry-sotnik/)

**Developer:** [Sedin Basic](https://www.linkedin.com/in/sedinbasic/)

## How to cite

> Complexity Group. (2026). *California's Food Insecurity* [Interactive dashboard]. https://complexity-group.github.io/dashboard-california-food-insecurity/

## Research methods disclosure

During the preparation of this page, Complexity Group used Claude (Claude Opus 5.6, Anthropic) to assist with designing the page layout and charts, writing the HTML, CSS and JavaScript code, checking the data against the Census Bureau's published tables, and drafting the explanatory text. After using this tool, Complexity Group reviewed, edited, and validated all code and outputs and takes full responsibility for the final product.

## License

GNU General Public License v3.0 only (SPDX: `GPL-3.0-only`). See `LICENSE`. The license does not cover the source data, the team photos or the built-in typefaces, which remain under their own terms.
