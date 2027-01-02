# Linux COUNT and text index follow-up

[Raw measurements](linux-long.csv) include 144 blocks and 433.14 seconds of timed work. Each block lasted at least three seconds. Values below are arithmetic means of block averages in milliseconds per query. Each round reversed execution order. Two rounds per build and case give limited information about variability.

Ubuntu x86-64, CPU 4 on i5-13600H, Delphi 37 and FPC 3.2.2 release builds with assertions disabled ($C- or -Sa-). The [previous comparison](LINUX-COMPARISON.md) describes the baseline. The current baseline uses BI 5244368. Each library imported the same million seeded orders and 20 zones once. The timer includes SQL execution, JSON decoding, result verification and Python loop overhead. It excludes import. The fastest counts mostly measure the cost of a complete API request.

## Final builds

| Query | Delphi base | Delphi final | FPC base | FPC final |
|---|---:|---:|---:|---:|
| COUNT(*) | 4.621 | 0.01058 | 6.071 | 0.01658 |
| GROUP BY region | 16.517 | 16.053 | 32.788 | 30.737 |
| DISTINCT region | 14.131 | 10.949 | 29.089 | 24.433 |
| JOIN SUM | 9.055 | 10.988 | 24.610 | 22.848 |
| JOIN WHERE | 31.280 | 31.553 | 25.141 | 24.840 |
| GROUP BY amount | 11.792 | 10.769 | 11.961 | 13.386 |
| COUNT(*) WHERE | 12.868 | 12.801 | 12.953 | 13.871 |

The final suite uses base/final for Delphi and fpc/finalf for FPC. The reverse suite loaded Delphi final first and repeated four rounds. JOIN SUM still regressed from 9.128 to 10.831 ms. DISTINCT improved from 14.089 to 11.049 ms. The Delphi count-only and final binaries have identical SHA-256 digests. The FPC text changes cannot explain the Delphi regression. The FPC integer grouping and filtered count regressions also need investigation. None of these three queries qualifies for direct counting.

## Controlled builds

In the count suite, Delphi 0.5.0 (old) took 4.306 ms and base took 4.593. The compiled TMeasure.Accumulate tested the direct sum and extrema flags before jumping to AccumulateGeneral on every row. Folding the general body back into Accumulate and removing that dispatch (route, count experiment only) took 3.613 ms. This isolates the cost of the dispatch path including compiler code generation. It does not assign individual instruction costs.

TSummary.Fill now validates all measures before counting an unfiltered, ungrouped direct input. It uses row cardinality and subtracts missing values where required. Scanning the missing bitmap still takes linear time. Filters, groupings, expressions and mixed measures retain the normal path. In the counts suite fixed and countf contain this change alone. COUNT(region) took 4.638 to 0.0113 ms on Delphi and 6.088 to 0.0174 on FPC.

FPC's generated code calls the generic comparer indirectly and uses fpc_ansistr_compare_equal. TRowIndex now calls the RTL byte hasher directly. The equality helper checks identity and code pages before comparing bytes, retaining Pascal equality for different code pages. The strings suite used countf as ref and tested each change separately on the same short region keys.

| FPC query | ref | hash | eq | both |
|---|---:|---:|---:|---:|
| GROUP BY region | 34.374 | 31.370 | 32.215 | 30.532 |
| DISTINCT | 29.435 | 26.441 | 27.506 | 24.821 |
| JOIN SUM | 24.961 | 24.505 | 24.636 | 23.138 |
| JOIN WHERE | 25.613 | 24.758 | 25.189 | 24.718 |

The final FPC build also removes the unused comparer field. Compare within each suite. These results cover short ASCII keys and do not establish the same speedup for arbitrary encodings or lengths.

## Reproduce the final suite

Run on Linux from the repository root with the four libraries and the original seeded CSV files. The runner generates the data if both files are absent.

~~~sh
python3 benchmarks/long_blocks.py --cpu 4 --seconds 3 --rounds 2 \
  --cases count group20 distinct join_sum join_where group1000 count_filter \
  --libs base=base.so final=final.so fpc=basef.so finalf=finalf.so
~~~
