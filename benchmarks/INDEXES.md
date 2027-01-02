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

## Text key comparison

[Text results](text-results.csv) compare BI commit `06e8efb` with the text index that stores the RTL hash alongside the row number. Use the same build commands above, adding `-Assembly` to both builds for FPC listings. Run the new harness for both libraries.

```powershell
python benchmarks/text_data.py
foreach ($target in 'd32','d64','f32','f64') {
    $bits=$target.Substring(1)
    foreach ($data in 'short','medium','long','miss') {
        & "build/measure/after/d$bits/IndexBench.exe" "build/measure/before/$target/TeeBISQL.dll" "build/measure/after/$target/TeeBISQL.dll" 275 4 $data
    }
}
python benchmarks/unwind.py build/measure/after/f32 build/measure/after/f64
```

All inputs contain one million fact rows. The short case uses 20 region codes, medium uses 1,000 labels, and long uses 10,000 path-like labels. The miss case uses 2,000 fact keys with 1,000 matching dimension keys. Only the join excludes unmatched rows. The two Win64 long-key repeats used 650 ms with reversed library order. Results are reported in the same before/after direction throughout.

The text slots require 8 bytes in Win32 and 16 bytes in Win64, twice the previous head-only storage. For 1,000 distinct labels this adds 8 KiB or 16 KiB for 2,048 slots. The source strings are still shared. A hash match requires full string equality. Rehashing reuses the saved hashes.

The FPC 3.2.2 listings contained 22 static local-unwind call sites on Win64 and zero on Win32, both before and after. The listings include generated methods that the linker can discard. The seven PartialSum exits are alternative parser exits. The single MatchRows exit follows the fallback when partial aggregation cannot be used. No local unwind appears in the normal key lookup or aggregation loop. Counts are static sites, not runtime call counts.

## Measure expressions

[Expression results](expression-results.csv) compare BI 96959ad with the prepared integer evaluator and typed accumulation using the same one million facts. Append `expr` to the IndexBench command with 150 ms windows and logical CPU 4. Each DLL gets four alternating windows per query with at least one complete execution per window. Import is excluded. The CSV includes sample counts because slow queries can have only four observations. Each target compares its own before and after results byte for byte. The float query still evaluates the expression through Variant and accumulates the Double directly.
