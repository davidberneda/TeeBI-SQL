# MIN/MAX and filtered inner joins

The baseline is BI ed35ceb with TeeBI-SQL 1a92505. The candidate prepares scalar MIN/MAX in TMeasure, binds the SELECT against the joined schema before matching rows, and uses the existing numeric filter evaluator on the corresponding input column. A nullable input retains the original predicate for final evaluation. Filters that need both inputs stay on the joined result. The existing partial SUM optimization is unchanged.

## Measurements

Milliseconds per query, baseline → candidate. The [CSV](extrema-join.csv) includes sample counts for both passes. The table uses the longer pass with DLL order reversed. Each DLL ran four alternating windows of 400 ms or longer, pinned to logical CPU 4. Each query ran to completion and returned the same JSON in both DLLs. Absolute timings varied across passes. Compare within each pair.

| Query | Delphi Win32 | Delphi Win64 | FPC Win32 | FPC Win64 |
|---|---:|---:|---:|---:|
| sum | 6.20 → 6.16 | 5.41 → 5.39 | 6.00 → 6.06 | 5.04 → 5.27 |
| min_max | 22.37 → 12.48 | 20.02 → 10.88 | 18.95 → 13.52 | 18.61 → 10.90 |
| filter | 6.00 → 4.25 | 3.96 → 3.67 | 5.54 → 4.24 | 5.06 → 3.86 |
| join_sum | 9.64 → 9.18 | 10.85 → 10.13 | 19.35 → 19.55 | 19.27 → 19.91 |
| all_rows | 54.79 → 53.99 | 63.41 → 63.17 | 74.74 → 76.26 | 76.46 → 72.20 |
| group_mm | 34.27 → 24.35 | 33.27 → 24.66 | 43.09 → 35.93 | 42.22 → 32.54 |
| join_where | 255.19 → 15.95 | 291.06 → 18.98 | 339.78 → 20.49 | 332.16 → 21.66 |

Use the [Windows release benchmark](RELEASE-WINDOWS.md) with the same seeded million orders, Delphi 37 and FPC 3.2.2, assertions off. Build each revision in its own directory with BuildIndexes.ps1. Run the candidate IndexBench with the release dataset, first with the baseline DLL first and 200 ms windows, then the candidate DLL first and 400 ms windows. This experiment ran the seven queries above in isolation from the other release cases.

The join_where query retains amounts of at least 950. The all_rows control counts matches with amount at least 1, so it admits every order. The group_mm query computes both extrema per region. The remaining controls cover ordinary SUM, a standalone WHERE, and a grouped JOIN without a predicate.

## Correctness

All four libraries matched SQLite on 200 SQL fixtures. The API tests cover duplicate keys, missing values, integer and floating point conditions on either input, OR across both inputs, empty results and grouped filters. In a separate Win64 comparison of 140 joins per compiler, 12 previously returned extra groups with NULL sums. All 12 changed results matched SQLite. This comparison does not imply that every unoptimized filter path suppresses empty groups.
