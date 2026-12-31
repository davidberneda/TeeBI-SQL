# Linux x86-64 compiler comparison

Both builds used the same TeeBI sources on Ubuntu 26.04.1 LTS, Intel Core i5-13600H, pinned to logical CPU 4. Delphi 13.2 was cross-compiled on Windows and FPC 3.2.2 was built on Debian 13. Both ran natively on the Ubuntu host. This compares the two library builds, including their RTL, string handling and feature sets. FPC excludes HTML, GeoJSON and XLSX.

- Delphi Release flags were `$O+ $C- $D- $L- $R- $Q-`.
- Free Pascal used `-O3 -Xs -g- -Sa- -Cr- -Co-` in Delphi mode with PIC.
- Run `python3 benchmarks/compilers.py 4` after placing the two binaries under build/linux64 and build/linux64-fpc. This regenerates orders.csv and zones.csv in build and writes compilers.json there.

The seeded workload has 1,000,000 orders and 20 zones-table rows. Each process imported both CSVs once. Process order was Delphi, FPC, FPC, Delphi. Times are medians in milliseconds, with two import samples and ten samples per query after one warm-up per process. Query times include the C API and Python JSON decoding. All 15 query outputs matched. A ratio above 1 favors Delphi.

| Case | Delphi ms | FPC ms | FPC / Delphi |
|---|---:|---:|---:|
| import | 128.15 | 157.58 | 1.23 |
| count | 4.33 | 7.25 | 1.68 |
| sum | 8.00 | 11.37 | 1.42 |
| min_max | 15.64 | 21.02 | 1.34 |
| filter | 5.77 | 7.73 | 1.34 |
| between | 12.23 | 16.20 | 1.32 |
| and | 87.69 | 171.78 | 1.96 |
| like | 58.47 | 158.22 | 2.71 |
| distinct | 156.97 | 289.58 | 1.84 |
| top10 | 216.68 | 240.85 | 1.11 |
| group20 | 46.83 | 69.52 | 1.48 |
| group1000 | 60.01 | 69.18 | 1.15 |
| having | 46.81 | 69.57 | 1.49 |
| join_count | 69.35 | 157.72 | 2.27 |
| join_sum | 10.30 | 89.55 | 8.69 |
| join_where | 545.45 | 469.97 | 0.86 |

The JOIN with aggregation took 10.21–10.50 ms for Delphi and 90.02–91.10 ms for FPC in a separate fresh-session check, including the first execution. Adding WHERE reversed the lead, with 538–550 ms for Delphi and 476–482 ms for FPC. The cause remains open.

Peak process RSS including Python was 148.1–148.4 MiB for Delphi and 147.4 MiB for FPC. File sizes were 10,253,832 and 3,872,576 bytes respectively.

## SHA-256

- Delphi `8d14a963171211e6b02dab46568370d58abaaa1025e02c6899f0c98e122dbc58`
- FPC `17b28d74dd70d0f343dd2f27f1bfebe8182801635357f031b8725bd9a432a1aa`
