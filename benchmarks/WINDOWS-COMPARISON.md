# Windows comparison with TeeBI-SQL 0.5.0

**Shared machine.** Other jobs ran during these measurements. Compare the paired results first for changes between TeeBI versions. Use the cross-engine numbers as indicative timings on this host. Small differences can change direction under load. These measurements are unsuitable for precise release speed claims.

The candidate uses TeeBI-SQL 0a527d9 and BI ba610b2. The baseline uses v0.5.0 (b6745d0) and BI 3ef70b0. All eight libraries were rebuilt with Delphi 37 or FPC 3.2.2, optimization on, assertions, range checks and overflow checks off. The Delphi baseline .text sections matched both published Windows ZIPs. The FPC baselines were built from source. All 200 Pascal sources and includes in the local 0.5.0 BI archive matched the baseline revision after normalizing line endings.

## Findings

- In the paired test the candidate won all 40 pairs for each of ten queries, including SUM, MIN/MAX, both grouping cardinalities and all three joins. The largest gain was the filtered join, at 13.85 to 17.98 times the baseline speed.
- Import and AND on FPC Win32 were around 3% slower in paired measurements. The original process runs showed substantially more variation. Recheck on an idle host before treating small changes as regressions.
- DuckDB led 13 of the 15 SQL cases in this run. SQLite led COUNT(*) and Delphi Win32 led the grouped SUM join. TeeBI still took longer than SQLite for the mixed AND condition, LIKE and ORDER BY with LIMIT 10 across all four builds.

## Original million-row workload

[run.py](run.py) generates 1,000,000 orders with seed 130 and 20 zone rows. Times are milliseconds. Peak is process memory in MiB, including Python. Init includes library or module loading. Load covers orders only. Queries include materializing results in Python. Each process warmed each query once and measured seven runs. The table shows medians of three independent process medians. Group, filter and join outputs matched the generator. [All trials and ranges](windows-trials.csv).

| Target | Init | CSV | Group | Filter | Join | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| SQLite | 4.97 | 821.89 | 364.31 | 30.76 | 417.05 | 44.16 |
| DuckDB | 191.68 | 156.63 | 10.75 | 1.99 | 13.96 | 88.55 |
| 0.5.0 Delphi Win64 | 9.50 | 186.49 | 67.83 | 7.91 | 19.03 | 92.32 |
| Current Delphi Win64 | 11.28 | 185.30 | 28.96 | 9.17 | 19.25 | 92.35 |
| 0.5.0 Delphi Win32 | 7.79 | 144.99 | 76.02 | 7.92 | 15.10 | 67.70 |
| Current Delphi Win32 | 10.36 | 132.38 | 21.64 | 4.57 | 12.38 | 67.61 |
| 0.5.0 FPC Win64 | 7.60 | 189.65 | 76.87 | 11.25 | 80.24 | 122.06 |
| Current FPC Win64 | 5.93 | 161.35 | 30.54 | 3.93 | 22.73 | 122.01 |
| 0.5.0 FPC Win32 | 8.33 | 189.90 | 64.54 | 8.46 | 92.39 | 74.65 |
| Current FPC Win32 | 8.72 | 241.27 | 48.72 | 7.79 | 34.63 | 74.72 |

## Identical SQL

[syntax.py](syntax.py) runs 15 statements on the same files, with one warm-up and five timed calls per process. Each target used three processes. All row values and ordering matched SQLite. The table gives median milliseconds. Each TeeBI cell is **0.5.0 → current**. These are separate runs from the preceding table.

| Query | SQLite | DuckDB | Delphi Win32 | Delphi Win64 | FPC Win32 | FPC Win64 |
|---|---:|---:|---:|---:|---:|---:|
| count | 0.06 | 0.48 | 6.66 → 8.65 | 7.05 → 5.64 | 6.39 → 6.32 | 6.21 → 5.96 |
| sum | 24.50 | 1.02 | 11.32 → 8.56 | 11.55 → 5.81 | 9.74 → 5.82 | 9.95 → 5.51 |
| min_max | 38.01 | 1.41 | 21.09 → 15.75 | 24.43 → 11.46 | 17.99 → 13.33 | 18.23 → 10.97 |
| filter | 21.19 | 1.54 | 6.89 → 5.24 | 7.36 → 3.85 | 6.98 → 4.09 | 6.75 → 3.61 |
| between | 26.43 | 1.69 | 14.45 → 15.58 | 16.98 → 10.99 | 14.88 → 10.10 | 14.26 → 10.10 |
| and | 32.45 | 4.27 | 101.72 → 98.72 | 148.25 → 99.36 | 124.43 → 124.32 | 119.02 → 118.26 |
| like | 33.48 | 3.68 | 85.61 → 88.06 | 95.87 → 89.65 | 125.87 → 120.94 | 119.58 → 117.45 |
| distinct | 226.48 | 9.48 | 151.62 → 145.68 | 141.54 → 147.80 | 210.14 → 206.62 | 221.05 → 213.06 |
| top10 | 31.65 | 2.39 | 227.29 → 222.69 | 233.57 → 239.66 | 224.30 → 228.42 | 204.45 → 200.35 |
| group20 | 260.54 | 10.74 | 68.88 → 22.07 | 63.77 → 17.94 | 57.71 → 27.80 | 57.54 → 28.45 |
| group1000 | 226.30 | 3.49 | 72.92 → 16.17 | 76.38 → 11.87 | 62.24 → 14.21 | 58.59 → 10.56 |
| having | 258.01 | 10.88 | 72.15 → 21.50 | 54.61 → 18.15 | 58.18 → 27.69 | 60.98 → 28.82 |
| join_count | 120.98 | 9.18 | 74.37 → 64.39 | 67.68 → 66.48 | 112.00 → 67.27 | 134.40 → 71.13 |
| join_sum | 337.88 | 13.01 | 15.90 → 10.54 | 13.95 → 11.31 | 65.69 → 20.25 | 73.29 → 19.77 |
| join_where | 37.68 | 8.84 | 349.22 → 18.79 | 274.77 → 18.83 | 383.73 → 21.42 | 412.80 → 21.48 |

## Same-core check under shared load

The paired run used logical CPU 3 for both DLLs in each process. The CPU was selected once from five seconds of pre-run utilization. Other processes were free to use it. Both sessions loaded the same files before timing. Six primary cases ran first. The other nine and import ran later on the same logical CPU. Each query had a warm-up, followed by 10 pairs alternating which DLL ran first. All query results matched between versions. The import_both row times both CSV imports into a fresh session, with the order count checked outside the timer. Each cell gives the median of the ten **baseline time / current time** ratios, followed by the number of faster candidate runs out of ten. Above 1 means faster. [Raw paired milliseconds](windows-pairs.csv).

| Case | Delphi Win32 | Delphi Win64 | FPC Win32 | FPC Win64 |
|---|---:|---:|---:|---:|
| import_both | 1.00× (2/10) | 1.01× (7/10) | 0.97× (2/10) | 1.02× (7/10) |
| count | 1.01× (7/10) | 1.14× (10/10) | 1.00× (5/10) | 1.13× (9/10) |
| sum | 1.84× (10/10) | 1.82× (10/10) | 1.72× (10/10) | 1.94× (10/10) |
| min_max | 1.67× (10/10) | 1.74× (10/10) | 1.34× (10/10) | 1.64× (10/10) |
| filter | 1.69× (10/10) | 1.49× (10/10) | 1.69× (10/10) | 1.87× (10/10) |
| between | 1.20× (10/10) | 1.11× (10/10) | 1.36× (10/10) | 1.41× (10/10) |
| and | 1.02× (8/10) | 1.04× (8/10) | 0.97× (3/10) | 1.02× (7/10) |
| like | 1.00× (4/10) | 1.04× (8/10) | 1.04× (9/10) | 1.03× (8/10) |
| distinct | 1.00× (5/10) | 1.00× (5/10) | 1.04× (9/10) | 1.04× (10/10) |
| top10 | 1.01× (8/10) | 1.01× (5/10) | 1.00× (4/10) | 1.00× (6/10) |
| group20 | 3.48× (10/10) | 3.10× (10/10) | 2.07× (10/10) | 2.12× (10/10) |
| group1000 | 4.37× (10/10) | 5.11× (10/10) | 4.46× (10/10) | 5.32× (10/10) |
| having | 3.47× (10/10) | 3.07× (10/10) | 2.06× (10/10) | 2.12× (10/10) |
| join_count | 1.08× (10/10) | 1.06× (10/10) | 1.68× (10/10) | 1.81× (10/10) |
| join_sum | 1.43× (10/10) | 1.26× (10/10) | 3.38× (10/10) | 3.68× (10/10) |
| join_where | 15.49× (10/10) | 13.85× (10/10) | 17.98× (10/10) | 16.22× (10/10) |

## Restaurant import

The [restaurant benchmark](restaurants.py) loads 25,359 records from JSON or native BI files into fresh sessions. Seven timed loads per format follow one warm-up, alternating format order. The borough counts matched the JSON source. Values below are medians in milliseconds. [Individual loads](windows-restaurants.csv).

| Target | JSON | Native BI |
|---|---:|---:|
| 0.5.0 Delphi Win64 | 388.65 | 18.75 |
| Current Delphi Win64 | 396.36 | 19.32 |
| 0.5.0 Delphi Win32 | 333.51 | 17.29 |
| Current Delphi Win32 | 335.52 | 16.94 |
| 0.5.0 FPC Win64 | 706.07 | 16.16 |
| Current FPC Win64 | 696.91 | 16.42 |
| 0.5.0 FPC Win32 | 689.3 | 15.95 |
| Current FPC Win32 | 692.64 | 16.62 |

## Reproduction

Use 64-bit CPython 3.14.7 with DuckDB 2.0.1, SQLite 3.50.4 and psutil 7.2.2. Place the 32-bit embedded Python 3.14.7 distribution with psutil 7.1.1 at build/bench32. DuckDB and SQLite are x64 references, each with its original default thread settings. The Win32 and Win64 columns describe TeeBI. FPC uses the headless build.

Use git archive to extract the two BI revisions separately. From this repository root run benchmarks/BuildIndexes.ps1 for each extracted sources directory with -Sources and -Tag old05 or -Tag current06. Specify -Fpc32, -Fpc64 and -Fpc32Units for local compiler paths. The API and project source files are identical at both SQL revisions. The current06 directory name identifies the working candidate only.

Run these in sequence from the repository root with the 64-bit interpreter and the BI sample data at ../BI/sampledata.

~~~powershell
python benchmarks/windows_comparison.py
python benchmarks/windows_pairs.py extra
python benchmarks/windows_pairs.py remaining
~~~

The scripts write process results under build/windows-comparison. The first runs the original two benchmark functions in separate processes, rotating target order. The second runs six paired queries and the original restaurant benchmark using the prepared library layout. The third adds the remaining pairs. The historical benchmark JSON files are unchanged.
