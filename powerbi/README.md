# Power BI Desktop project

Open **RideStats.pbip** in a current version of Power BI Desktop for Windows. Keep the original report and model folders together. The older project file still opens the same report. If prompted, enable Power BI project and enhanced report format support. Select **Home → Refresh** after opening. The project contains an embedded historical extract, so the refresh requires no local CSV path or account credentials.

The Year and Day type slicers filter three cards and three charts. Switch to 2012 and compare workdays with weekends and holidays. Select a month or hour to explore how the mix of casual and registered rides changes.

### Model

The Demand table has one row for each combination of year, month, day type and clock hour observed in the source. The Power Query partition decompresses the local JSON extract and assigns column types. The calculation uses observed hour counts as weights. For example, the DAX measures are defined as follows.

```dax
Total rides = SUM(Demand[Registered]) + SUM(Demand[Casual])
Recorded hours = SUM(Demand[Observations])
Rides per hour = DIVIDE([Total rides], [Recorded hours])
Registered share = DIVIDE(SUM(Demand[Registered]), [Total rides])
```

Two additional measures divide each rider segment’s count by recorded hours. All visual bindings refer to the [semantic model](Spoke.SemanticModel/model.bim). The report uses all recorded hours. For the complete-day shift comparison see the [Excel workbook](../reports/Shift-coverage.xlsx).

### Reconciliation after refresh

| Selection | Total rides | Recorded hours | Rides per hour |
|---|---:|---:|---:|
| Both years | 3,292,679 | 17,379 | 189.5 |
| 2011 | 1,243,103 | 8,645 | 143.8 |
| 2012 | 2,049,576 | 8,734 | 234.7 |

To change the source snapshot, review its fields and update the expected file fingerprint before rebuilding with [the pipeline](../src/pipeline.py) and [the project generator](../src/powerbi.py). Regeneration replaces the generated report definitions, so keep custom Desktop changes separately.
