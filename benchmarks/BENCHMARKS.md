# One million sales rows

On Windows x64, the published TeeBI-SQL v0.6.0 preview had the lowest median
for the grouped JOIN. Polars had the lowest medians for CSV loading, grouping
and filtering. These results describe this dataset and include Python overhead.

See the [earlier v0.3.0 results](https://github.com/davidberneda/TeeBI-SQL/blob/c00ae6e/benchmarks/BENCHMARKS.md)
for historical context. The runs were separate, so differences cannot be attributed
to engine changes alone. See the [paired Windows comparison](WINDOWS-COMPARISON.md)
and [selection benchmarks](SELECT.md) for controlled comparisons with v0.5.0.

Median elapsed time in milliseconds, peak working set in MiB. Lower is better.

| Engine | Init | CSV | Group | Filter | Join | Peak |
|---|---:|---:|---:|---:|---:|---:|
| TeeBI-SQL 0.6.0 | 22.30 | 127.62 | 15.36 | 2.58 | 10.16 | 91.74 |
| DuckDB 2.0.1 | 120.27 | 98.53 | 11.30 | 1.98 | 14.32 | 99.47 |
| SQLite 3.50.4 | 2.98 | 660.79 | 259.66 | 22.23 | 343.99 | 42.76 |
| Polars 2.2.0 | 265.46 | 16.01 | 3.92 | 0.63 | 13.05 | 252.93 |
| pandas 3.1.2 | 448.96 | 46.14 | 48.75 | 1.53 | 106.29 | 135.96 |

## Reproduce

Use Windows x64, CPython 3.14.7 and the [v0.6.0 release](https://github.com/davidberneda/TeeBI-SQL/releases/tag/v0.6.0).
Extract `TeeBISQL.dll` from `TeeBI-SQL-0.6.0-windows-x64.zip` into `build/Win64`.
The runner checks its SHA-256 before generating data. From the repository root run

```powershell
python -m venv build/bench-env
build/bench-env/Scripts/python.exe -m pip install duckdb==2.0.1 polars==2.2.0 pandas==3.1.2 numpy==2.6.0 psutil==7.2.2
build/bench-env/Scripts/python.exe benchmarks/run.py
```

The [runner](run.py) replaces build/orders.csv, build/zones.csv and
[results.json](results.json). This run used Windows 11 build
26300, Intel family 6 model 186, 20 logical processors, default thread counts.
The 7,893,095-byte CSV contains 20 regions and integer amounts from 1 to 1000
(seed 130). All 15 runs matched independent Python totals.

- Init includes importing the Python binding and opening the engine where applicable.
- CSV measures eager loading into memory. SQLite uses Python csv and executemany.
  Other engines use their CSV readers. Filesystem caches were left warm.
- Group sums by region. Filter sums amounts of 950 or more. Join matches each
  region to a 20-row lookup and sums by four zones. Lookup loading is excluded.
  pandas and Polars use equivalent eager dataframe operations. Timings include
  materializing the small results in Python. No explicit indexes were added.
- Each engine ran in three fresh processes in rotating order. Queries ran once
  to warm up and seven times for timing. The table shows medians across processes
  of each query median. Peak includes Python, imports and all operations.
  These numbers describe one workload and include wrapper overhead.
- The published Win64 DLL is 5,898,240 bytes.

## Loading the same restaurant records in two formats

The [TeeBI sample collection](https://github.com/Steema/TeeBI/tree/master/sampledata)
includes 25,359 New York restaurant records. TeeBI-SQL loaded the native pair
`Restaurants.bi` and `Restaurants.databi` in **18.73 ms** versus **377.41 ms**
for JSON, about **20.2x faster** on the same Windows machine.

Run `python benchmarks/restaurants.py ../BI/sampledata` with a checkout of
[the sample files](https://github.com/Steema/TeeBI/tree/e7addbb0e603b29a5508cbfd18b7a473eb57a360/sampledata).
The script wraps the newline-delimited objects in mongo_restaurants.json into
one JSON array before timing. Native files are already prepared. Times cover
only the load call in a fresh session, alternating formats in one process
after one warm-up each. Every run matched the source counts for all six borough
labels, including Missing. Nested fields were not compared.

| Format | Seven loads in ms |
|---|---|
| JSON | 368.37, 385.43, 375.41, 377.41, 391.02, 376.89, 388.68 |
| Native pair | 18.49, 18.49, 19.27, 18.73, 19.07, 18.63, 19.00 |

## SQL syntax comparison on the development build

Win64 with [TeeBI 46fbe80](https://github.com/Steema/TeeBI/commit/46fbe80), before further GROUP BY work. The v0.2.0 release uses the earlier join implementation.
All four engines executed the [same 15 SQL statements](syntax.py) over the million rows described above. Polars uses SQLContext here. pandas has no equivalent built-in SQL execution API, so the earlier dataframe comparison remains separate.

Elapsed milliseconds including SQL execution and result conversion to Python. Each cell is the median of three fresh process medians, with one warm-up and five timed calls per query. Data loading is excluded. All ordered result rows matched SQLite in every trial. The input has no nulls and only 20 distinct region labels.

| Query | TeeBI-SQL | DuckDB | Polars SQL | SQLite |
|---|---:|---:|---:|---:|
| count | 11.378 | 0.987 | 1.024 | 0.138 |
| sum | 21.956 | 2.285 | 1.196 | 41.390 |
| min_max | 37.951 | 2.160 | 0.783 | 74.464 |
| filter | 14.117 | 3.564 | 1.264 | 55.906 |
| between | 21.164 | 5.039 | 2.124 | 71.044 |
| and | 229.661 | 7.508 | 1.842 | 69.651 |
| like | 159.134 | 6.494 | 3.821 | 73.404 |
| distinct | 263.882 | 14.811 | 55.766 | 541.697 |
| top10 | 378.322 | 5.277 | 3.730 | 81.037 |
| group20 | 103.224 | 17.539 | 7.683 | 643.561 |
| group1000 | 101.515 | 5.492 | 6.553 | 508.633 |
| having | 90.420 | 16.296 | 5.562 | 612.139 |
| join_count | 133.501 | 15.188 | 10.274 | 243.314 |
| join_sum | 28.026 | 21.858 | 19.695 | 694.644 |
| join_where | 515.756 | 15.278 | 6.885 | 59.675 |

The grouped join benefits from partial aggregation. Adding WHERE uses the general join path and costs substantially more. ORDER BY with LIMIT and combined predicates also merit investigation. These results apply to this distribution and machine.

Use the Python environment above and a Win64 DLL built from the indicated TeeBI revision. The script regenerates build/orders.csv and build/zones.csv and replaces [syntax.json](syntax.json), which records SQL, engine versions, DLL digest and individual trial medians.

~~~powershell
build/bench-env/Scripts/python.exe -B benchmarks/syntax.py build/Win64/TeeBISQL.dll
~~~

## Linux compiler comparison

[Current Linux validation and comparison with 0.5.0, DuckDB and SQLite](LINUX-COMPARISON.md)

[Delphi 13.2 and Free Pascal 3.2.2 on the same Linux CPU](compilers.md)
