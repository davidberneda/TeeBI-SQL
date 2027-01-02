# Text index follow-up on Linux and Windows

The FPC changes recovered most of the text performance lost in [the previous comparison](LINUX-PATHS.md). The clearest Linux improvements were in DISTINCT and JOIN. Linux grouping was sensitive to the test process. See the separate runs below.

Reference commits are BI 179fe35 and TeeBI-SQL f74d835. [Raw data](text-paths.csv) contain 360 timed blocks lasting 1083.95 seconds in total, including diagnostic candidates. Each block lasted at least three seconds. Release builds used Delphi 13 (compiler 37) with $C- and FPC 3.2.2 with -Sa-. Both used TEEBI_VERIFY_RELEASE. Each session imported one million seeded orders and 20 zone rows before timing. Each block executed complete SQL requests including JSON decoding and checked every result against the first session. CPU affinity was logical CPU 4. Each round reversed execution order. Times in ms/query are arithmetic means of block averages. Compare within each process, especially on the shared Windows host.

## Main comparison

Two rounds each. db and da are Delphi before and after. fb and fa are FPC before and after. Linux, win32 and win64 are separate processes. The Delphi Linux libraries were byte-identical and the PE .text sections were identical on each Windows target. Treat differences in Delphi times as a control for variability.

| Platform | Query | Delphi before | Delphi after | FPC before | FPC after |
|---|---|---:|---:|---:|---:|
| Linux64 | DISTINCT | 9.31 | 9.05 | 26.17 | 24.26 |
| | GROUP BY region | 16.06 | 15.79 | 30.81 | 32.43 |
| | JOIN SUM | 8.21 | 8.20 | 23.33 | 21.23 |
| | JOIN WHERE | 31.62 | 31.67 | 24.83 | 24.60 |
| | GROUP BY amount | 10.96 | 11.09 | 11.48 | 10.20 |
| Win32 | DISTINCT | 9.50 | 9.55 | 21.25 | 20.14 |
| | GROUP BY region | 16.42 | 16.87 | 29.82 | 27.11 |
| | JOIN SUM | 9.25 | 9.28 | 20.35 | 18.62 |
| | JOIN WHERE | 16.18 | 16.14 | 20.25 | 20.25 |
| | GROUP BY amount | 10.87 | 10.85 | 10.78 | 10.75 |
| Win64 | DISTINCT | 12.23 | 12.59 | 21.14 | 19.93 |
| | GROUP BY region | 17.95 | 16.09 | 27.57 | 25.00 |
| | JOIN SUM | 10.81 | 10.92 | 20.20 | 19.21 |
| | JOIN WHERE | 18.28 | 18.43 | 21.77 | 21.61 |
| | GROUP BY amount | 9.57 | 9.06 | 11.10 | 9.33 |

## Follow-up with FPC loaded first

The reverse suites loaded the new FPC library first and the old library second. Linux ran four rounds and each Windows platform ran two. The Win64 DISTINCT difference narrowed to 0.6%. Integer grouping does not use text lookup, so its variation cannot be attributed directly to the new string comparison.

| Platform | DISTINCT | GROUP BY region | JOIN SUM |
|---|---:|---:|---:|
| Linux64 | 26.20 → 24.16 | 30.86 → 29.24 | 23.45 → 21.17 |
| Win32 | 22.38 → 20.69 | 30.85 → 28.22 | 21.53 → 20.62 |
| Win64 | 21.05 → 20.92 | 29.56 → 26.17 | 21.67 → 20.55 |

Two more Linux processes tested GROUP BY region. With only FPC in original order (forwardLinux, four rounds), it took 30.82 → 29.43 ms. Loading all four libraries in reverse order (fourLinux, two rounds) gave 30.90 → 29.32 ms. Neither the number of libraries nor the FPC order alone explains the slower main run. No hardware cause was established.

The long and miss suites used the million-row inputs from text_data.py with the join key renamed to labelkey in SQL. With 10,000 long keys FPC Linux took 62.90 → 62.94 ms. With half the probes drawn from outside the dimension it took 26.90 → 25.72 ms.

## What changed

FPC assembly showed repeated StringCodePage calls, repeated address calculations for the same bucket and a call chain from Add to Insert and InsertText. The controls suites tested caching the stored key's code page, enabling inlining of the two insertion methods and combining them. Linux DISTINCT took 26.24, 26.31, 24.32 and 24.10 ms respectively for base, cache, inline and both. Linux JOIN SUM took 23.42, 21.99, 23.37 and 21.86 ms. These are whole-build comparisons, including layout effects.

The probe suites added slot pointer reuse, with cached code page (ptr) and without (plain). The final FPC ANSI path consumes the slot immediately before any resize, updates the page on replacement, checks equality on hash collisions and delegates mixed code pages to Pascal equality. The slot stays 16 bytes on FPC x64 and grows from 8 to 12 bytes on FPC Win32. The delphi suites tested pointer reuse on Unicode keys. Linux JOIN SUM slowed from 8.23 to 8.71 ms, so the final Delphi code keeps the existing index-based lookup.

## Compatibility and reproduction

Both Linux builds matched SQLite on 200 cases. The expanded check.py passed on all six targets, including empty, duplicate and accented keys. Delphi 12 Win32 and Win64 also passed with normal sources and with a temporary copy forcing the pre-35 generic comparer branch. XE4 was unavailable. The new ANSI types and code page calls are behind FPC guards. Actual compilation with Delphi XE4 remains unverified.

Use the Python interpreter matching the library architecture. Use a fresh process for each suite. Supply .dll paths on Windows.

~~~sh
python benchmarks/long_blocks.py --seconds 3 --rounds 2 --cpu 4 --cases distinct group20 join_sum join_where group1000 --libs db=dense.so da=dchosen.so fb=fbase.so fa=fchosen.so
python benchmarks/long_blocks.py --seconds 3 --rounds 4 --cpu 4 --cases group20 distinct join_sum --libs fa=fchosen.so fb=fbase.so
~~~
