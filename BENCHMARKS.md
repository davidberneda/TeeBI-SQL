# One million sales rows

On this Windows machine, Polars was fastest for loading and querying. SQLite used the
least peak memory. TeeBI-SQL loaded the CSV in 259 ms and took 550 ms for the
join and aggregation. The join is the clearest opportunity for improvement.

Median elapsed time in milliseconds, peak working set in MiB. Lower is better.

| Engine | Init | CSV | Group | Filter | Join | Peak |
|---|---:|---:|---:|---:|---:|---:|
| TeeBI-SQL 0.2.0 | 43.71 | 259.00 | 100.54 | 14.09 | 549.71 | 118.39 |
| DuckDB 2.0.1 | 277.01 | 234.83 | 15.37 | 2.84 | 17.83 | 100.77 |
| SQLite 3.50.4 | 7.22 | 1470.52 | 546.81 | 42.66 | 670.63 | 40.81 |
| Polars 2.2.0 | 631.69 | 31.86 | 5.07 | 1.26 | 14.13 | 228.75 |
| pandas 3.1.2 | 1095.64 | 85.33 | 84.51 | 4.08 | 219.46 | 135.36 |

## Reproduce

Use Windows x64, CPython 3.14.7 and the [v0.2.0 release](https://github.com/davidberneda/TeeBI-SQL/releases/tag/v0.2.0).
Place TeeBISQL.dll in `build/Win64`. From the repository root run

```powershell
python -m venv build/bench-env
build/bench-env/Scripts/python.exe -m pip install duckdb==2.0.1 polars==2.2.0 pandas==3.1.2 numpy==2.6.0 psutil==7.2.2
build/bench-env/Scripts/python.exe benchmarks/run.py
```

The [runner](benchmarks/run.py) replaces build/orders.csv, build/zones.csv and
[results.json](benchmarks/results.json). The original run used Windows 11 build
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
- The Win64 TeeBI-SQL DLL is 5,067,776 bytes. For context the DuckDB and Polars
  native Python extensions were 45,141,504 and 163,447,808 bytes. These are
  individual files with different features and dependencies. SQLite ships with
  Python here and pandas distributes its code across multiple extensions.

## Loading the same restaurant records in two formats

The [TeeBI sample collection](https://github.com/Steema/TeeBI/tree/master/sampledata)
includes 25,359 New York restaurant records. TeeBI-SQL loaded the native pair
`Restaurants.bi` and `Restaurants.databi` in **37.56 ms** versus **679.90 ms**
for JSON, about **18.1x faster** on the same Windows machine.

Run `python benchmarks/restaurants.py ../BI/sampledata` with a checkout of
[the sample files](https://github.com/Steema/TeeBI/tree/e7addbb0e603b29a5508cbfd18b7a473eb57a360/sampledata).
The script wraps the newline-delimited objects in mongo_restaurants.json into
one JSON array before timing. Native files are already prepared. Times cover
only the load call in a fresh session, alternating formats in one process
after one warm-up each. Every run matched the source counts for all six borough
labels, including Missing. Nested fields were not compared.

| Format | Seven loads in ms |
|---|---|
| JSON | 703.18, 721.67, 601.18, 720.78, 679.90, 645.06, 595.15 |
| Native pair | 37.93, 34.89, 30.28, 37.56, 40.69, 39.57, 27.40 |
