# Experimental CSV reader comparison

Delphi 37, Windows x64, one thread, warm filesystem cache. Both readers were
compiled into [FastCSVBench](FastCSVBench.dpr) from the same TeeBI checkout
(ff66e0d with the experimental reader and SQL selector). BI.CSV.pas is unchanged.
These direct reader timings are separate from the published SQL DLL results.

| Reader | Minimum ms | Median ms | Maximum ms | Round medians ms |
| --- | ---: | ---: | ---: | --- |
| TBICSV.FromFile | 103.90 | 108.71 | 214.30 | 130.62 / 106.12 / 107.65 |
| TBIFastCSV.TryFromFile | 15.58 | 16.81 | 29.11 | 20.32 / 16.49 / 16.76 |
| Polars 2.2.0 | 18.58 | 20.10 | 26.63 | 19.83 / 22.03 / 19.36 |

[Three rounds](fast-csv.csv) each start with one warm-up per reader and 12
alternating Delphi pairs. The pooled median ratio is 6.47. Fast finished under
20 ms in 30 of 36 trials. The host was shared and timings varied.
After each Delphi round a separate Python process with POLARS_MAX_THREADS=1
timed 12 eager pl.read_csv calls after one warm-up. It checked the shape and
amount sum (500581257) after each load and released the frame outside timing.
Polars was measured separately through Python and infers Int64 rather than
Int32. This is a workload reference, not a paired engine ranking.

Timing includes opening the file, reading, inference and materialization.
After each load the harness checks column names, kinds, lengths, missing
flags and ordered values against the classic reference, outside the timer.
All 72 Delphi loads matched on 1,000,000 rows and two columns. Fast path rejection
fails the benchmark. Destruction is excluded.

The optional reader uses the classic reader on a header and one data row,
then reads ASCII codes and small integers from a whole-file buffer capped
at 128 MiB. It caches 256 text entries. Use TBIFastCSV.FromFile for automatic
fallback. Unsupported data late in the file may cost a second read.
This workload does not establish parity for arbitrary CSV files.

The reader counts line feeds eight bytes at a time. On x86/x64, a two-column
layout with a fixed-width 1-3 byte code and a nonnegative integer can use
packed cache keys. Other supported layouts use the general byte decoder.

## SQL selection

Set the process-wide TSQLParser.CSVReaderMode in BI.SQL before running queries.
The setting applies to .csv files. TSV and other readers are unchanged.

- TCSVReaderMode.Classic (default) uses TBICSV.
- TCSVReaderMode.Automatic tries TBIFastCSV and falls back to TBICSV.
- TCSVReaderMode.Fast raises ESQLParser on unsupported input.

## Reproduce from the TeeBI-SQL root

Use a Delphi command prompt with both updated units in ../BI/sources.
The seed-130 CSV is 7,893,095 bytes, SHA-256
`8329d3a29008369cbe35840aa3744dc615ac68207e9348ac536068a394ab2dc3`.
The first command regenerates build/orders.csv and build/zones.csv.

```powershell
python -c "import sys; sys.path.insert(0,'benchmarks'); import run; run.generate()"
New-Item -ItemType Directory -Force build/csvfinal | Out-Null
dcc64 -Q -B '-$O+' '-$C-' '-$R-' '-$Q-' '-NSSystem;Winapi;System.Win;Data;Xml;Data.Win;Web;Soap;Datasnap' -U../BI/sources -I../BI/sources -N0build/csvfinal -Ebuild/csvfinal benchmarks/FastCSVBench.dpr
build/csvfinal/FastCSVBench.exe build/orders.csv
```
