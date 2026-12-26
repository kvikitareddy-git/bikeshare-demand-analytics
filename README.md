# RideStats · Capital Bikeshare demand analysis

**When should a bike-share operator schedule one three-hour support shift each day?**

**5–8 pm on workdays, noon–3 pm on weekends and holidays.** Compared with an evening shift every day, this schedule would have covered **39,727 more recorded rides** with the same staff-hours in the 2012 test sample.

I used Python and SQL to analyze **3.29 million rentals** in Washington, DC. The Excel workbook lets you test alternate hours, and the dashboard shows how demand changes by month and day type.

![Two hourly ride profiles showing the evening workday peak and midday weekend peak](reports/coverage.png)

[Download the dashboard](https://github.com/kvikitareddy-git/bikeshare-demand-analytics/raw/refs/heads/main/reports/dashboard.html) · [Download the Excel workbook](https://github.com/kvikitareddy-git/bikeshare-demand-analytics/raw/refs/heads/main/reports/Shift-coverage.xlsx) · [Power BI project](powerbi/) · [Operations brief](reports/brief.md) · [SQL analysis](sql/analysis.sql)

### Explore the results

- **Browser** — Save `dashboard.html` using the download link above and open it in a browser. You can also use GitHub’s download button on the [dashboard file](reports/dashboard.html). Select a year and day type, inspect an hour, sort months or export a CSV. The shift test has a fixed evaluation period. The dashboard works offline.
- **Excel** — Open [Shift-coverage.xlsx](reports/Shift-coverage.xlsx). Change the yellow start hour in **Coverage C22** from 13 to 12 or 17. The workbook recomputes how many weekend and holiday rides fall inside the shift. The Windows and Hourly sheets show the arithmetic.
- **Power BI Desktop** — Download the full project. Open [RideStats.pbip](powerbi/RideStats.pbip) on Windows and click **Refresh** to populate the embedded historical dataset. See the [Power BI guide](powerbi/README.md).

### What the test found

The analysis ranked all 22 possible three-hour windows within a day on **305 complete days in 2011**. It then applied those hours to **350 complete days in 2012**. The fixed benchmark uses the best single window across all 2011 days.

| Schedule | Workdays | Weekends and holidays | 2012 rides inside shift | Share of rides |
| --- | --- | --- | ---: | ---: |
| Fixed | 17:00–20:00 | 17:00–20:00 | 528,709 | 26.45% |
| By day type | 17:00–20:00 | 12:00–15:00 | 568,436 | 28.43% |

The difference was **1.99 percentage points** using unrounded values. Across the 112 weekend and holiday dates, midday covered more rides on 105. The daily advantage varied, so the [monthly test](reports/monthly_test.csv) checks whether the result depended on a single month.

**Operational decision.** Validate the pattern with current station-level data before running a weekend pilot. Track bike availability, empty docks, service requests and overtime. The historical records do not measure staff workload or lost demand.

### Reproduce the analysis

Use Python 3.11 or 3.12 with SQLite 3.25 or later. The source CSV is included. After installing dependencies, the standard build runs offline.

```bash
python -m venv .venv
# macOS and Linux
source .venv/bin/activate
# Windows PowerShell users can instead run .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/pipeline.py
python src/powerbi.py
python src/figure.py
python -m unittest discover -s tests -v
```

The pipeline verifies the original file, validates the reporting fields, creates `build/rides.csv` and `build/rides.db`, and writes the CSV reports, audit and offline dashboard. The Power BI and figure scripts rebuild the corresponding deliverables. Excel is a separate, formula-driven workbook with a snapshot of the same 24 hourly totals by year and day type. The tests check the saved results against the case study.

To download the source again, run `python src/pipeline.py --refresh`. It checks the file fingerprint before replacing the snapshot. Optional browser checks require Playwright and Chromium. Run `python -m pip install playwright`, `python -m playwright install chromium`, then `python tests/check_dashboard.py`.

Example queries for the generated SQLite database follow.

```sql
SELECT * FROM comparison;
SELECT * FROM monthly_test ORDER BY month;
SELECT segment, start_hour, covered
FROM candidates WHERE priority <= 2 ORDER BY segment, priority;
```

### Project map

| Question | Evidence |
|---|---|
| Which observations are reliable? | [Python cleaning and validation](src/pipeline.py), [quality report](reports/quality.json), [field definitions](data/README.md) |
| What changed year over year? | [Monthly rates and growth](reports/by_month.csv), [hourly rider mix](reports/hourly_profile.csv) |
| How were the start times selected? | [SQLite views](sql/analysis.sql), [ranked training windows](reports/candidates.csv) |
| Did the selected schedule work in a different year? | [Holdout comparison](reports/comparison.csv), [business recommendations](reports/brief.md) |
| How can another analyst check the work? | [Regression tests](tests/test_pipeline.py), [dashboard source](dashboard/), [Power BI generator](src/powerbi.py) |

### Data and scope

H. Fanaee-T, [Bike Sharing](https://doi.org/10.24432/C5W894), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The data describes 3,292,679 completed rentals in Washington, DC during 2011–2012. This is an independent historical case study. The shift length and the two staffing policies are hypothetical. See [provenance and transformations](data/README.md).
