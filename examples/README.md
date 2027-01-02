# Run the examples

## Dynamic pivots

Run each script once in a fresh session. Both create their own sample data.

- [pivot.sql](pivot.sql) puts months on rows and years across columns. January has sales in both years. February has no value for 2025.
- [calendar-pivot.sql](calendar-pivot.sql) derives both dimensions from a date. The result includes all twelve months, even those without orders.

To compare monthly sales across years, put `COLUMNS` after the year dimension.
TeeBI discovers the years from the data. Run [pivot.sql](pivot.sql) to create the sample table and see the result.

```sql
SELECT SUM(Amount) AS Total FROM MonthlySales
GROUP BY SalesMonth, SalesYear COLUMNS
ORDER BY SalesMonth DESC;
```

| SalesMonth | 2024 | 2025 |
| --- | ---: | ---: |
| Jan | 10 | 15 |
| Feb | 20 | NULL |

With any explicit layout, unmarked dimensions default to `ROWS`. Without
layout suffixes, TeeBI retains its automatic layout. Use `ROWS` on both
dimensions to keep the years on rows. For a date field, use
`GROUP BY MONTH(SoldOn) ROWS, YEAR(SoldOn) COLUMNS` for a twelve-month calendar.

Scripts and the library return flat columns. Two column dimensions produce
names such as `Jan_2025`. Multiple aggregates add a measure prefix such as
`Total_2025` or `N_2025`. Use aliases to control those prefixes. Empty cells
give `NULL` for SUM and zero for COUNT. A missing column key gets a `NULL` heading.
Filters may leave empty categories in the grid. Use plain aggregates without
`HAVING` or arithmetic on aggregate results.

Run `python tests/check.py` from the repository root after building the library to verify both results.

## Excel and HTML selectors (v0.5.0 preview)

Run [worksheet.sql](worksheet.sql) with network access to group sales from
the public workbook on berneda.com. The eight sample rows total 760.
For an offline HTML example, [html_tables.py](html_tables.py) creates two tables
and selects the second one by ID and by position. Both examples require
a build with the corresponding importers enabled.

## PDF text tables (Delphi builds)

Run `SELECT City, Amount FROM 'sales.pdf' ORDER BY City` from this directory.
The [sample PDF](sales.pdf) contains Paris (10) and Rome (21).
See [PDF limitations](../docs/files.md#query-a-pdf).

## Sales examples

Clone the repository and open a terminal in this directory. Extract the library
for your process architecture from [Releases](https://github.com/davidberneda/TeeBI-SQL/releases)
and put it next to [sales.csv](sales.csv). Keep the working directory here so
the engine can find the CSV. The sales examples sum the Amount column and print

```json
[{"columns":["total"],"rows":[[31]]}]
```

The [C example](sales.c) imports the file into a session first. The other
examples query the file directly. See the [API guide](../docs/api.md) for
result ownership and the [file guide](../docs/files.md) for joins and imports.

Run `python formats.py` with v0.2.0 to query [orders.xml](orders.xml) and print CSV, XML and Markdown.

## Scripting

| Example | Run |
| --- | --- |
| [Python 3](sales.py) | `python sales.py` uses the standard ctypes module. |
| [Node.js](sales.cjs) | Install `npm install koffi@3`, then run `node sales.cjs`. |
| [PHP 8](sales.php) | Enable the FFI extension and run `php -d ffi.enable=1 sales.php`. |

## C and C++

On Linux, build [C](sales.c) and [C++](sales.cpp) against the shared library.

```sh
cc -I.. sales.c -L. -lTeeBISQL -Wl,-rpath,'$ORIGIN' -o sales-c
c++ -std=c++17 -I.. sales.cpp -L. -lTeeBISQL -Wl,-rpath,'$ORIGIN' -o sales-cpp
./sales-c
./sales-cpp
```

On Windows x64 with the RAD Studio command prompt, use

```bat
bcc64x -I.. -o c-sales.exe sales.c TeeBISQL.dll
bcc64x -static -I.. -o cpp-sales.exe sales.cpp TeeBISQL.dll
c-sales.exe
cpp-sales.exe
```

## Windows

- [Delphi and Free Pascal](Pascal/) use a single class to manage the session and result buffers. The [low-level Delphi example](Sales.dpr) calls the C API directly. Run `dcc64 Sales.dpr` and then `.\Sales.exe`.
- [C#](Sales.cs) uses P/Invoke. With the .NET 10 SDK, run `dotnet run --file Sales.cs` with the DLL directory on PATH. Alternatively, in PowerShell 7 x64, run the following from a fresh session.

```powershell
[Environment]::CurrentDirectory = $PWD.Path
Add-Type -Path ./Sales.cs -OutputAssembly ./SalesExample.dll
Add-Type -Path ./SalesExample.dll
[Sales]::Main()
```

## Rust

Build [sales.rs](sales.rs) with Rust 1.82 or newer. Windows uses raw DLL
imports. On Linux set LD_LIBRARY_PATH for the executable.

```sh
rustc --edition 2021 sales.rs -L . -o rust-sales
LD_LIBRARY_PATH=. ./rust-sales
```

On Windows run `rustc --edition 2021 sales.rs -o rust-sales.exe` followed by
`.\rust-sales.exe`.

## Java and Kotlin

[Java](Sales.java) and [Kotlin](Sales.kt) share a small [JNI adapter](salesjni.c).
Set JAVA_HOME to your JDK. Build the adapter once for your platform.

Windows x64 with RAD Studio and a JDK, in cmd.exe

```bat
bcc64x -I.. -I"%JAVA_HOME%\include" -I"%JAVA_HOME%\include\win32" -shared -o salesjni.dll salesjni.c TeeBISQL.dll
```

Linux with a JDK

```sh
cc -shared -fPIC -I.. -I"$JAVA_HOME/include" -I"$JAVA_HOME/include/linux" salesjni.c -L. -lTeeBISQL -Wl,-rpath,'$ORIGIN' -o libsalesjni.so
```

Compile the Java class first, including when using Kotlin.

```sh
javac Sales.java
java "-Djava.library.path=." Sales
kotlinc Sales.kt -classpath . -d .
kotlin -J-Djava.library.path=. -classpath . SalesKt
```

## Swift on macOS

[Swift](sales.swift) imports the C header directly. Use a matching Intel or
Apple Silicon library.

```sh
swiftc -import-objc-header ../teebi_sql.h sales.swift -L. -lTeeBISQL -Xlinker -rpath -Xlinker @executable_path -o swift-sales
./swift-sales
```

## Dart and Flutter

[The Dart CLI example](sales.dart) uses dart:ffi. From a new directory, run `dart create -t console teebi_example`, copy
sales.dart, sales.csv and the native library into teebi_example, then run

```sh
cd teebi_example
dart pub add ffi
dart run sales.dart
```

In Flutter, reuse the FFI bindings. Package the library for the target ABI,
open it by its packaged name and pass an absolute path to a readable CSV file.
For bundled assets, copy the asset to an app file first.

## Verification

The Windows x64 examples for C, C++, C#, Delphi, Rust, Python, PHP, Node.js,
Java and Kotlin returned 31. The Swift and Dart examples have not been run.

## Combine files with v0.4.0

Run [sources.sql](sources.sql) in this directory with only the two supplied
CSVs. The expected totals are 145 for orders.csv and 31 for sales.csv.
Run [python sources.py](sources.py) to compare the same totals after packing
the files into temporary ZIP and USTAR archives. The demo also reads
`sales.csv.gz`. These archive examples require the v0.5.0 preview.
With Koffi installed, run
`node sales.cjs --files` to execute the same SQL from Node.js. The Python
and Node.js examples load the native library from the working directory.
See [QuerySources](Pascal/QuerySources.dpr) for direct use of TSQLParser.
