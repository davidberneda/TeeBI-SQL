# Selection and filter benchmarks

Baseline BI ba610b2 with TeeBI-SQL 0a527d9 compared with partial sorting, indexed single-column DISTINCT and prepared predicates. This is a separate comparison from the [0.5.0 benchmark](WINDOWS-COMPARISON.md).

Each cell gives the median milliseconds before → after on one million orders. All queries used logical CPU 3 on a shared Windows host, with one warm-up per DLL and 16 pairs alternating the execution order. Each result had to match the baseline exactly. Times include Python JSON decoding and exclude import. Small differences should be rechecked on an idle host. [Raw pairs](select-pairs.csv).

| Query | Delphi Win32 | Delphi Win64 | FPC Win32 | FPC Win64 |
|---|---:|---:|---:|---:|
| count | 6.39 → 6.35 | 5.21 → 5.41 | 6.49 → 6.36 | 5.46 → 5.38 |
| sum | 6.15 → 6.15 | 5.49 → 5.37 | 6.00 → 5.98 | 4.91 → 4.92 |
| min_max | 12.40 → 12.56 | 11.14 → 11.01 | 13.37 → 13.88 | 10.82 → 11.00 |
| filter | 3.92 → 3.92 | 3.70 → 3.71 | 4.02 → 4.12 | 3.52 → 3.52 |
| between | 11.39 → 11.52 | 10.71 → 11.00 | 10.10 → 10.70 | 9.86 → 10.16 |
| and | 91.03 → 14.65 | 93.23 → 14.06 | 124.07 → 17.54 | 116.83 → 18.48 |
| like | 79.33 → 28.61 | 85.51 → 24.24 | 125.29 → 25.79 | 116.83 → 28.47 |
| distinct | 121.77 → 11.51 | 140.31 → 13.22 | 205.66 → 21.99 | 206.78 → 21.07 |
| top10 | 196.61 → 13.08 | 195.08 → 12.77 | 223.43 → 13.15 | 222.88 → 13.18 |
| group20 | 17.03 → 16.53 | 17.38 → 15.01 | 27.28 → 26.89 | 31.00 → 29.53 |
| group1000 | 13.70 → 13.24 | 11.06 → 10.69 | 13.75 → 13.53 | 10.66 → 10.92 |
| having | 17.22 → 16.64 | 17.37 → 15.12 | 27.59 → 27.04 | 30.58 → 29.82 |
| join_count | 48.58 → 48.82 | 58.18 → 58.35 | 64.08 → 63.79 | 67.38 → 67.12 |
| join_sum | 9.20 → 9.11 | 11.20 → 10.87 | 19.60 → 19.41 | 19.72 → 18.92 |
| join_where | 16.52 → 16.55 | 19.62 → 18.99 | 22.25 → 22.49 | 21.74 → 21.91 |

The four targeted queries improved in all 256 pairs. BETWEEN was slightly slower on every build, with the largest change on FPC Win32 (10.10 to 10.70 ms).

## Scope

- ORDER BY with a bounded result sorts only the partitions needed for LIMIT and OFFSET when sorting the projected table. It still materializes and partitions the result.
- DISTINCT uses TRowIndex on one direct Int32, Int64 or text source column. A separate flag keeps NULL distinct from zero and empty text. Other projections retain the existing search.
- Mixed AND chains preserve left-to-right short circuiting. Direct numeric comparisons, text equality and literal LIKE without ESCAPE can bypass Variant evaluation. Nullable or unsupported terms retain the original evaluator.
- The four builds passed 200 SQLite fixtures and the API checks. In 288 additional comparisons per Win64 compiler, 24 changed DISTINCT results matched SQLite.

## Reproduction

Use the Python and compiler setup in the Windows comparison above, with assertions disabled. Build the baseline under build/measure/current06 and the candidate under build/measure/selectfinal. Use the original orders.csv and zones.csv. Run with the matching Python architecture and replace d64 with d32, f32 or f64 for the other targets.

~~~powershell
python benchmarks/windows_pairs.py compare d64 3 current06 selectfinal 16
~~~
