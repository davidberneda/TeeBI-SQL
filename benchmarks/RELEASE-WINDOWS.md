# Windows release check against v0.5.0

The candidate uses the working trees based on TeeBI-SQL c293f07 and BI 96959ad with the prepared arithmetic evaluator, typed accumulation and date literal binding. The baseline uses the native x86 and x64 Windows ZIPs checked against the archived v0.5.0 SHA256SUMS. Both sides use Delphi. The candidate builds enforce disabled assertions. The archived binaries were measured as shipped.

## Results

Median milliseconds for a warm query over one million orders. Negative changes mean less time. Import is excluded. The harness checks every JSON response byte for byte and includes result release in the timed interval. Each DLL ran four alternating windows of at least 300 ms on logical CPU 4. [Sample counts and medians](release-windows.csv) include two earlier runs before date binding. The 550 ms repeat covered selected queries. Absolute times varied between runs. MIN/MAX took longer in the final run on both targets and in the longer repeat. The size of the grouped JOIN improvement varied considerably.

| Query | Old x86 | New x86 | Change | Old x64 | New x64 | Change |
|---|---:|---:|---:|---:|---:|---:|
| count | 7.45 | 7.72 | +3.6% | 7.86 | 6.82 | -13.2% |
| sum | 15.18 | 7.76 | -48.9% | 14.82 | 8.46 | -42.9% |
| min_max | 25.55 | 30.41 | +19.0% | 27.15 | 28.36 | +4.5% |
| filter | 8.21 | 6.46 | -21.4% | 7.13 | 4.69 | -34.2% |
| between | 18.92 | 16.64 | -12.0% | 15.86 | 14.19 | -10.6% |
| and | 160.92 | 148.87 | -7.5% | 167.49 | 134.69 | -19.6% |
| like | 103.80 | 109.03 | +5.0% | 132.70 | 102.62 | -22.7% |
| distinct | 147.80 | 159.17 | +7.7% | 202.31 | 192.28 | -5.0% |
| top10 | 258.08 | 221.48 | -14.2% | 273.09 | 287.74 | +5.4% |
| group20 | 85.24 | 22.34 | -73.8% | 65.76 | 18.16 | -72.4% |
| group1000 | 71.14 | 16.75 | -76.5% | 89.26 | 16.10 | -82.0% |
| having | 74.43 | 19.34 | -74.0% | 67.84 | 24.16 | -64.4% |
| join_count | 69.45 | 58.02 | -16.4% | 77.44 | 78.60 | +1.5% |
| join_sum | 15.83 | 11.43 | -27.8% | 31.74 | 11.66 | -63.3% |
| join_where | 298.94 | 295.76 | -1.1% | 386.77 | 351.28 | -9.2% |

## Reproduction

Generate the orders and zones fixtures from the repository root with the seeded generator in run.py. Use BuildIndexes.ps1 to build the candidate DLLs and matching IndexBench executables. Extract the two previous DLLs to separate directories. Repeat with d32 and the x86 baseline for Win32.

```powershell
python -c "import sys; sys.path.insert(0,'benchmarks'); import run; run.generate()"
build/measure/rcverify/d64/IndexBench.exe build/rc-test/64/TeeBISQL.dll build/measure/rcverify/d64/TeeBISQL.dll 300 4 release
python tests/compare_release.py ../BI/tests/SQLConformance.sql build/rc-test/64/TeeBISQL.dll build/measure/rcverify/d64/TeeBISQL.dll build/measure/rcverify/f64/TeeBISQL.dll
```

The Python comparison needs a matching library architecture. It compares ordered JSON row values against SQLite using a fresh session per case. All 200 cases matched for Delphi and FPC on both Windows architectures. Win32 used a native runner with the same SQLite references. The date comparison failed on FPC before binding literals. The API tests cover both operand orders and a date range. Windows validation does not cover Linux, macOS, Android or package installation.
