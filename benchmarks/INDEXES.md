# Windows index benchmarks

The [results](index-results.csv) compare the same 1,000,000 fact rows and 1,000 dimension rows in each DLL. Timings are median milliseconds for one warm C API query, including JSON output and release. A negative percentage means less time. Samples are repeated measurements on the same loaded data. The harness checks every result against the first before-build result. It also supports comparing Delphi with FPC directly.

Run from the repository root with Delphi and FPC on PATH. The Delphi-compiled harness calls both compilers' DLLs through the same ABI. Pass -Fpc64 and -Fpc32 for explicit compiler paths. For a standalone FPC Win32 distribution without a config, also pass -Fpc32Units pointing to its units\i386-win32 directory.

```powershell
python benchmarks/index_data.py
./benchmarks/BuildIndexes.ps1 -Tag before -Sources <baseline-source-directory>
./benchmarks/BuildIndexes.ps1 -Tag after -Sources ..\BI\sources
foreach ($target in 'd32','d64','f32','f64') {
    $bits=$target.Substring(1)
    & "build/measure/after/d$bits/IndexBench.exe" "build/measure/before/$target/TeeBISQL.dll" "build/measure/after/$target/TeeBISQL.dll" 145 4
}
```

The last two arguments select the minimum milliseconds per window and zero-based logical CPU. Pick an available CPU below 32 for both architectures. Four rounds alternate the order of the two libraries. The result columns are query, before ms, after ms, before sample count and after sample count. Windows load varied, so small differences across separate runs are less reliable than paired changes.

Both builds in the recorded comparison include the Int64 import correction. Earlier FPC imports truncated some wide integers, making the joins incomparable. The baseline uses the previous hash and grouping logic. The after build changes integer hashing, bucket probing, group preparation and position calculation. The native code sections of the measured DLLs matched clean rebuilds of the integrated changes. The builds use RELEASE and TEEBI_VERIFY_RELEASE, Delphi -$C- and FPC -Sa-. Both the library and the harness reject enabled assertions.

| Key | Contents |
| --- | --- |
| sparse | Signed Int32 values spaced by 65536 |
| wide | Signed Int64 values spaced by 2^32, all with low word 17 |
| labelkey | Text labels |
| dense | Consecutive Int32 values starting at -500 |
| bigkey | Consecutive Int64 values around 2^40 |
| multi | Two grouping columns with 20 and 50 distinct values |
| filter | Ungrouped filtered sum as a control |

Each join groups the matched rows by four zones. Each single-key grouping returns 1,000 sorted groups. The wide input schema, text distribution and native measurement differ from the Python benchmark in run.py.
