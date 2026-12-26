# Weekend staffing at Capital Bikeshare

## Decision for operations

Test a noon–3 pm weekend and holiday shift in locations that still show a midday peak. Keep the 5–8 pm workday shift unchanged during the pilot.

## Why test a different schedule?

The 2012 sample has 1,999,170 rentals on days with 24 recorded hours. A shift starting at 5 pm every day would have overlapped with 528,709 of those rentals. Moving weekend and holiday shifts to noon would have increased that count to 568,436.

| 2012 day type | Days | All rentals | Fixed evening | Day-specific | Difference |
|---|---:|---:|---:|---:|---:|
| Workday | 238 | 1,396,744 | 414,047 | 414,047 | 0 |
| Weekend or holiday | 112 | 602,426 | 114,662 | 154,389 | +39,727 |
| Total | 350 | 1,999,170 | 528,709 | 568,436 | +39,727 |

Weekend and holiday coverage rose from **19.03% to 25.63%**. The median difference was **342 rentals per affected day**. Midday performed better on 105 dates and worse on seven. The monthly difference ranged from +2,162 rides in March to +5,196 in September. See the [monthly breakdown](monthly_test.csv).

## How stable is the conclusion?

The fixed start was a close call. In 2011, the 5 pm shift beat 4 pm by just 32 rides across all complete days. Using 4 pm every day as an alternative benchmark would have covered 529,742 rides in the 2012 sample. The day-specific schedule still covered 38,694 more. Selection used 2011 only. The alternative is a sensitivity check.

All 17,379 records pass the rider-count check. There are 165 absent hour labels across 76 dates. The comparison excludes those dates, which could underrepresent quieter days. A second calculation using all recorded 2012 hours gives a similar difference of 40,535 rides, but the compared shifts may have unequal reporting coverage.

Demand also changed over time. Across all recorded hours, rentals per hour grew 63.2% from 2011 to 2012. September 2012 had the highest monthly total, 218,573. These patterns are another reason to check recent station data.

## What to measure next

1. **Station operations** should verify current hourly demand and identify comparable groups of stations. Record bike and dock availability before any change.
2. **Scheduling** should alternate the weekend shifts across matched station groups, maintaining equal staff-hours and tracking weather and large events.
3. **Analytics** should compare empty-station minutes per open hour, full-dock minutes, support response times and overtime. Report the midday and evening results separately so a loss of evening coverage is visible.

Rental counts measure completed trips. They cannot establish whether a staffing change would attract customers, reduce costs or prevent unmet demand. The source has no station inventory, staffing costs or service tickets.

[Source and methodology](../data/README.md) · [SQL comparison](../sql/analysis.sql) · [Excel scenario](Shift-coverage.xlsx)
