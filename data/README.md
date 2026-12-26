# Data source and validation

H. Fanaee-T (2013), [Bike Sharing](https://doi.org/10.24432/C5W894), UCI Machine Learning Repository. The hourly data covers Capital Bikeshare rentals in 2011 and 2012. Data licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The original [hour.csv](hour.csv) is reproduced unchanged from the [Udacity mirror](https://github.com/udacity/deep-learning-v2-pytorch/blob/master/project-bikesharing/Bike-Sharing-Dataset/hour.csv). Git blob ID `1592203bdf41d855ec8d254524df32e52cc2a11a`. The loader checks the SHA-256 digest before parsing. The derived tables rename fields, decode categories, check the calendar and aggregate counts.

| Reporting field | Source | Meaning |
|---|---|---|
| day | dteday | Local calendar date, formatted YYYY-MM-DD |
| yr | dteday, yr | Calendar year, checked against source codes 0 and 1 |
| hour | hr | Start of the local hourly interval, 0 through 23 |
| day_type | workingday, weekday, holiday | Monday through Friday excluding holidays, or weekend/holiday |
| weather | weathersit | One of four descriptive weather groups, retained for further exploration |
| casual | casual | Rentals classified as casual |
| registered | registered | Rentals classified as registered |
| rides | cnt | Completed rentals, equal to casual plus registered |

A rental is a trip. Multiple trips may belong to the same person. The file has no individual identifiers or station-level detail. The unused temperature, season, humidity and wind fields remain in the original snapshot.

### Quality rules

- Remove identical duplicates on the reporting fields and source ID. Stop on conflicting IDs or date/hour keys. Zero duplicates were found in this snapshot.
- Parse dates, require whole-number counts and check calendar fields and category ranges. Reject invalid totals, negatives and missing reporting fields.
- Treat each date as 24 nominal hour labels. Report absent labels separately. This convention does not resolve daylight saving changes or distinguish unreported hours from zero rentals.
- Use all observed hours for demand profiles and monthly rates. Hourly means divide the sum of trips by the number of observed records. Growth compares the same calendar month in consecutive years.
- Use fully recorded days for schedule selection and testing. Each shift includes its start and excludes its end. A shift beginning at 17:00 includes the 17, 18 and 19 records.
- Coverage is the sum of rides inside the shift divided by all rides in the same eligible sample. The difference between two unrounded shares is reported in percentage points.

See [quality.json](../reports/quality.json) and [the cleaning code](../src/pipeline.py).
