# Linux JOIN and COUNT regression investigation

The three regressions from [the previous experiment](LINUX-LONG.md) recovered. FPC text queries retain part of the previous improvement. DISTINCT lost the most, increasing 6.4% in the main comparison and 3.2% with reversed library loading.

[Raw data](linux-paths.csv) contain 140 blocks spanning 421.07 timed seconds. Each block lasted at least three seconds on logical CPU 4. Same Ubuntu x86-64 host, Delphi 37 and FPC 3.2.2, release builds with assertions off ($C- and -Sa-). One million orders and 20 zones. Each block repeatedly executed and verified the complete SQL request including JSON decoding. Import and warm-up were outside the timer. Results are means of two block averages in ms per query, reversing execution order in round two. Small differences should be interpreted cautiously.

## Before and after

The accepted suite compares the previous experiment's final sources (current and fpc) with the new sources (after and afterF). The independent start reference below is BI 5244368, before the count and FPC text changes.

| Query | Delphi before | Delphi after | FPC before | FPC after |
|---|---:|---:|---:|---:|
| JOIN SUM | 10.792 | 8.190 | 22.809 | 23.344 |
| GROUP BY amount | 9.907 | 9.097 | 13.314 | 11.390 |
| COUNT WHERE | 12.830 | 9.440 | 13.744 | 11.666 |
| COUNT(*) | 0.01038 | 0.01032 | 0.01617 | 0.01618 |
| GROUP BY region | 16.239 | 15.757 | 30.388 | 31.079 |
| DISTINCT | 10.868 | 8.964 | 24.493 | 26.052 |
| JOIN WHERE | 31.526 | 31.152 | 25.023 | 24.644 |
| SUM | 4.938 | 4.966 | 5.604 | 5.674 |
| MIN/MAX | 11.774 | 10.630 | 12.887 | 12.935 |

## Delphi

The count-only and previous final Delphi libraries were byte-identical. Sampling the instruction pointer during JOIN SUM located substantial work in MatchRows, the text bucket probe, the RTL FNV loop and Unicode equality. Comparing the linked start and previous binaries, the 107 instructions at 0x7f9b40 in the previous binary matched those at 0x7f99e0 in start after normalizing target addresses. The FNV loop and equality code moved by 0x30 bytes and also matched. This is evidence for sensitivity to code placement. Sampling cannot identify the precise hardware stall.

The hashes suite held the previous summary code constant. JOIN SUM took 9.090 ms at start (base), 10.784 ms before (current), 9.168 ms calling the RTL FNV-1a hash directly (fnv) and 10.755 ms with Bob Jenkins (bob). Direct FNV also improved DISTINCT and grouping. TRowIndex now calls THashFNV1a32 directly on recent Delphi versions and keeps the comparer fallback for older compilers. The experiment includes code layout changes and does not measure isolated call latency.

## FPC

The isolated suite rebuilt each combination in a clean source search path. Earlier diagnostic builds where the compiler picked a duplicate unit in the project directory were discarded. The start and chosen release binaries matched the independent baseline and final binaries by SHA-256.

| Query | start | onlycount | onlytext | before (both) | chosen |
|---|---:|---:|---:|---:|---:|
| GROUP BY amount | 11.849 | 13.154 | 11.959 | 13.416 | 11.367 |
| COUNT WHERE | 12.950 | 13.886 | 12.935 | 13.758 | 11.677 |

CountRows alone reproduces both slowdowns even though neither query enters it. FPC assembly added four instructions in the unfiltered, ungrouped branch of Fill. The instructions of FillGroups, DoAccumulate and BinIndex remained identical after normalizing local labels. BinIndex and Passes moved by 0x190 bytes in both pairs. This isolates the triggering source change. No specific cache or branch predictor mechanism was established.

The new code reduces work in the sampled methods without relying on alignment. PrepareBins chooses direct integer lookup for dense maps. FindDirect retains range checks. TMeasure.Prepare selects count, sum, extrema or general accumulation once. PassesPresent skips repeated missing and fallback checks in the path that already requires a prepared numeric column without missing values. Other filter paths retain Passes.

## Reversed library loading

| Suite and query | baseline | before | chosen |
|---|---:|---:|---:|
| reverseD JOIN SUM | 9.077 | 10.805 | 8.244 |
| reverseF DISTINCT | 29.229 | 25.435 | 26.251 |
| reverseF GROUP BY region | 32.751 | 30.411 | 30.890 |
| reverseF JOIN SUM | 24.807 | 22.821 | 23.386 |

Both final Linux builds passed 200 cases against SQLite. The expanded check.py passed on Delphi and FPC for Linux64, Win32 and Win64. Timing comparisons are Linux only.

~~~sh
python3 benchmarks/long_blocks.py --cpu 4 --seconds 3 --rounds 2 \
  --cases count group20 distinct join_sum join_where group1000 count_filter sum min_max \
  --libs current=final.so after=dense.so fpc=before.so afterF=chosen.so
~~~

Final Delphi SHA-256 is b896f48ec3fb47c7622d6439b4c2abff4e95972d4744fb726e96431b821aa7c5.
Final FPC SHA-256 is 2a30f645ea17c98d81de36ac15dba76b33a4d56cf003cb4d132cd35b1c08d3ee.
