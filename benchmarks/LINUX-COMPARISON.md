# Linux x86-64 comparison with 0.5.0

The candidate beat 0.5.0 in 290 of 300 pairs. Delphi COUNT(*) was consistently slower, including all 40 additional pairs with the library load order reversed (4.31 to 4.61 ms). The strongest gains were TOP 10 and the filtered join. DuckDB led 14 of the 15 cross-engine queries. SQLite led COUNT(*). Both current TeeBI libraries outperformed SQLite on the other 14 queries.

## Original workload

Median milliseconds across three fresh processes in rotating order on one million orders and 20 zone rows. CSV covers orders. Each query ran seven times after a warm-up. RSS in MiB is the Python process resident set at the end of the run, including the engine and imported data. Linux reports current RSS here, whereas the Windows runner reports peak working set. [All trials](linux-trials.csv).

| Target | Init | CSV | Group | Filter | Join | RSS |
|---|---:|---:|---:|---:|---:|---:|
| SQLite | 0.87 | 596.73 | 285.02 | 23.99 | 383.40 | 42.44 |
| DuckDB | 68.65 | 85.02 | 5.67 | 0.89 | 8.74 | 134.40 |
| Delphi 0.5.0 | 12.91 | 130.48 | 45.71 | 5.52 | 10.87 | 101.50 |
| Delphi current | 13.00 | 128.82 | 16.45 | 4.18 | 9.10 | 101.52 |
| FPC 0.5.0 | 4.16 | 160.94 | 65.79 | 7.89 | 96.26 | 111.36 |
| FPC current | 4.06 | 162.42 | 32.85 | 4.12 | 24.74 | 111.44 |

## Identical SQL across engines

The [15 SQL statements](syntax.py) ran separately in three fresh processes per engine with one warm-up and five measurements per query. Values show the median of process medians in milliseconds. All results including row order matched SQLite. TeeBI cells show **0.5.0 → current**. The cross-engine runs used default thread settings and included client-side result conversion.

| Query | SQLite | DuckDB | Delphi | FPC |
|---|---:|---:|---:|---:|
| count | 0.08 | 0.23 | 4.31 → 4.60 | 7.20 → 6.11 |
| sum | 28.19 | 0.64 | 8.25 → 5.01 | 11.57 → 5.65 |
| min_max | 46.63 | 0.74 | 14.59 → 10.73 | 20.73 → 12.73 |
| filter | 23.95 | 0.82 | 5.53 → 4.17 | 7.86 → 4.13 |
| between | 29.55 | 0.84 | 12.53 → 10.78 | 15.60 → 11.76 |
| and | 35.17 | 2.39 | 88.10 → 14.02 | 161.24 → 21.14 |
| like | 42.02 | 2.12 | 58.37 → 22.47 | 152.04 → 33.66 |
| distinct | 247.31 | 4.85 | 161.48 → 12.13 | 291.38 → 29.22 |
| top10 | 38.77 | 0.90 | 216.15 → 13.01 | 240.60 → 14.73 |
| group20 | 284.86 | 5.26 | 45.88 → 16.47 | 65.78 → 32.73 |
| group1000 | 249.76 | 2.23 | 62.53 → 11.19 | 66.68 → 11.87 |
| having | 286.31 | 5.54 | 45.76 → 16.48 | 65.77 → 33.18 |
| join_count | 144.77 | 6.13 | 69.43 → 65.68 | 164.45 → 92.58 |
| join_sum | 381.48 | 8.18 | 10.86 → 9.00 | 96.30 → 25.00 |
| join_where | 40.40 | 4.45 | 543.72 → 31.26 | 479.59 → 24.88 |

## Paired check

For each compiler both libraries ran in the same process on logical CPU 4. Each query used one warm-up per library and ten timed pairs, alternating which library ran first. Every result matched. Values give the median of the ten baseline/current ratios and the number of faster candidate runs. Above 1 means faster. [Raw pairs](linux-pairs.csv).

| Query | Delphi speedup | Faster pairs | FPC speedup | Faster pairs |
|---|---:|---:|---:|---:|
| count | 0.93× | 0/10 | 1.19× | 10/10 |
| sum | 1.61× | 10/10 | 2.03× | 10/10 |
| min_max | 1.35× | 10/10 | 1.63× | 10/10 |
| filter | 1.33× | 10/10 | 1.90× | 10/10 |
| between | 1.16× | 10/10 | 1.35× | 10/10 |
| and | 6.26× | 10/10 | 7.67× | 10/10 |
| like | 2.59× | 10/10 | 4.45× | 10/10 |
| distinct | 13.70× | 10/10 | 10.03× | 10/10 |
| top10 | 16.62× | 10/10 | 16.36× | 10/10 |
| group20 | 2.77× | 10/10 | 1.97× | 10/10 |
| group1000 | 5.31× | 10/10 | 5.46× | 10/10 |
| having | 2.77× | 10/10 | 1.97× | 10/10 |
| join_count | 1.02× | 10/10 | 1.80× | 10/10 |
| join_sum | 1.20× | 10/10 | 3.90× | 10/10 |
| join_where | 16.73× | 10/10 | 18.14× | 10/10 |

## Check against the shipped libraries

The SHA-256 of the baseline Delphi rebuild matched the release. The FPC rebuild on Ubuntu differed from the published binary, so the FPC comparison was repeated using the verified release ZIP. This check loaded the candidate first, then the release, reversing the earlier library load order. All results matched between versions. [Additional measurements](linux-published.csv).

| Compiler | Case | Published ms | Current ms | Median speedup | Faster pairs |
|---|---|---:|---:|---:|---:|
| delphi | count | 4.31 | 4.61 | 0.94× | 0/40 |
| fpc | count | 7.20 | 6.11 | 1.18× | 10/10 |
| fpc | sum | 11.53 | 5.68 | 2.03× | 10/10 |
| fpc | min_max | 20.64 | 12.65 | 1.63× | 10/10 |
| fpc | filter | 7.66 | 4.12 | 1.85× | 10/10 |
| fpc | between | 15.94 | 11.73 | 1.35× | 10/10 |
| fpc | and | 170.95 | 21.08 | 8.11× | 10/10 |
| fpc | like | 164.18 | 33.42 | 4.90× | 10/10 |
| fpc | distinct | 286.73 | 29.07 | 9.85× | 10/10 |
| fpc | top10 | 230.06 | 14.83 | 15.49× | 10/10 |
| fpc | group20 | 69.87 | 32.87 | 2.12× | 10/10 |
| fpc | group1000 | 69.37 | 12.40 | 5.59× | 10/10 |
| fpc | having | 69.83 | 32.63 | 2.14× | 10/10 |
| fpc | join_count | 154.35 | 90.13 | 1.71× | 10/10 |
| fpc | join_sum | 87.20 | 24.82 | 3.52× | 10/10 |
| fpc | join_where | 468.66 | 27.56 | 17.02× | 10/10 |

## Environment and validation

- Ubuntu 26.04.1 LTS, x86-64, Intel Core i5-13600H, 16 logical CPUs. CPython 3.14.4, DuckDB 2.0.1, SQLite 3.46.1 and psutil 7.2.2. The one-minute load average was 0.27 before the main run and 1.05 afterward.
- Baseline TeeBI-SQL b6745d0 (v0.5.0), BI 3ef70b0. Candidate TeeBI-SQL 521cfb6, BI 5244368. The library project and API units match across both SQL revisions.
- Delphi 37 cross-compiled with the Ubuntu SDK via CrossBuild.ps1. FPC 3.2.2 built natively on Ubuntu via BuildFPC.sh. Both versions use Release with assertions disabled, Delphi $C- and FPC -Sa-. TEEBI_VERIFY_RELEASE rejects assertions enabled at compile time. FPC uses the headless configuration.
- Each version passed its API suite on both compilers. The current Delphi library also passed test_sources.py including archive and loopback HTTP checks. The two current libraries matched SQLite on 200 of 200 SQLConformance.sql cases. Both baseline rebuilds matched 199 of 200. The date comparison in local-types-filter raised a Variant conversion error in both baseline libraries.

## Reproduction

Run from the TeeBI-SQL root on Linux after building both revisions in separate directories. The scripts use the original seeded generator and regenerate build/orders.csv and build/zones.csv. The benchmark writes its process records, pairs and metadata to build/linux-comparison. Supply the desired logical CPU and library paths in this order.

~~~sh
python3 benchmarks/linux_comparison.py 4   ../old/build/linux64/libTeeBISQL.so build/linux64/libTeeBISQL.so   ../old/build/linux64-fpc/libTeeBISQL.so build/linux64-fpc/libTeeBISQL.so
~~~

## SHA-256

- old-delphi `c357bba54c130e7b35bedd81c4a02b3de04d085bd76a547400cafb3b7dbdcec1`
- new-delphi `7e2fa8482accbac252b173ae5e74eb3a9d5ea07e158dad507ea47b782f95cfc4`
- old-fpc `21a80b3563efb7e8975a1cdb097d4d04df88a54897640ae2832ac5f0e44cb5b2`
- new-fpc `af79df53768bb39b7c973e7f9ba32463755ee346c26fca5992783265a3a44779`
- published-fpc `97ddb840a066b480c49b481e368b416115696cfa9aca64a7fc579d8267e9ed06`
