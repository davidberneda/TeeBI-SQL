# TeeBI-SQL

An embedded columnar SQL engine with a small C API. Deploy one native library
matching the host architecture. No server, Delphi installation, TeeChart or
runtime packages are required on the target Windows machine.

## Query a file

Save this as sales.csv in the working directory of your application.

```csv
Country,Amount
UK,10
UK,20
US,1
```

```sql
SELECT Country, SUM(Amount) AS total
FROM 'sales.csv'
GROUP BY Country
ORDER BY Country
```

The same syntax works with a JSON array of flat objects and in TeeBI's
BI.SQL.Script unit. Each direct file reference reads the file again.
Use single quotes and double embedded apostrophes. Only run trusted SQL.
Scripts can read local files with the permissions of the host process.

## Combine CSV and JSON rows

Run [combine.sql](examples/combine.sql) in a fresh session with the working
directory set to [examples](examples). The two INSERT statements append rows
from files with matching columns. The final query returns UK with 33 and US
with 1. This example also runs in TeeBI's SQLScript command-line tool.

## Join two files

Run [join.sql](examples/join.sql) from the examples directory.

```sql
SELECT c.Name, SUM(s.Amount) AS Total
FROM 'orders.csv' s
JOIN 'customers.json' c ON s.CustomerID = c.ID
GROUP BY c.Name
ORDER BY c.Name;
```

Ada has 15 and Leo has 30. The unmatched order is excluded. Use one JOIN
or INNER JOIN with two distinct aliases and one equality between qualified
integer keys or text keys. Text comparison is case-sensitive. Duplicate keys
produce all matching pairs. NULL keys never match. The engine materializes
the joined rows in memory before applying filters and aggregations.

## Native TeeBI tables

Query a single table with SELECT * FROM 'Animals.bi' or import it by name.
Keep Animals.databi alongside the schema. A .bidata file holds both in one file.
Multi-table containers are not supported.

## Reuse a table

```c
#include <stdio.h>
#include "teebi_sql.h"

int main(void) {
    teebi_db *db = teebi_open();
    if (!db) return 1;
    char *result = NULL;
    if (teebi_import(db, "Sales", "sales.csv") == 0)
        result = teebi_query(db, "SELECT SUM(Amount) AS total FROM Sales");
    int status = result ? 0 : 1;
    if (result) {
        puts(result);
        teebi_free(result);
    } else {
        fprintf(stderr, "%s\n", teebi_error(db));
    }
    teebi_close(db);
    return status;
}
```

```json
[{"columns":["total"],"rows":[[31]]}]
```

## API

See [teebi_sql.h](teebi_sql.h) for the C ABI and [check.py](check.py)
for a working Python ctypes example. Windows callers can load the exports
by name with LoadLibrary and GetProcAddress.

- teebi_open creates an isolated in-memory session. teebi_close releases it.
- teebi_import loads a CSV, JSON, .bi or .bidata file as a read-only table until close.
  Use a simple SQL identifier. Duplicate names fail.
- teebi_query runs a UTF-8 script. CREATE TABLE and changes to those tables
  persist across calls. Statements before an error are not rolled back.
  The buffered JSON array contains one object per SELECT, or [] for no results.
  Dates use ISO text. Missing and non-finite values become null.
- teebi_free releases a query result. Never free the borrowed teebi_error text.
- teebi_export writes one result set to a CSV or JSON file, replacing its
  contents. The extension selects the format. Import and export return zero
  on success. A failed query returns NULL. Read teebi_error immediately.

Serialize calls within the process. See [SQL conformance and benchmarks](https://github.com/Steema/TeeBI/blob/master/SQL.md)
for the underlying engine.

## Build from source

Use RAD Studio 13.2 command-line compilers on Windows. The default layout
has BI and TeeBI-SQL as sibling checkouts. The build reads the engine sources
directly from [TeeBI 37ea92b](https://github.com/Steema/TeeBI/commit/37ea92b37af2e1ecc38567f392f4871d302f9f57).

```powershell
.\Build.ps1 -TeeBI C:\GitHub\BI
.\CrossBuild.ps1 -TeeBI C:\GitHub\BI
python check.py
```

Build.ps1 builds Win32 and Win64. CrossBuild.ps1 builds Linux x64, macOS
Intel and Apple Silicon, and Android ARMv7 and ARM64. Use -Platforms to select
targets. Defaults assume the imported Ubuntu 26.04 SDK with GCC 15, macOS
13.3 SDK, and RAD Studio's Android NDK 27.1.12297006 (API 24). Override paths
with -LinuxSDK, -MacSDK and -NDK. Outputs go to build/<platform>.

The optional iosdevice64 and iossimarm64 targets require -DeviceSDK and
-SimulatorSDK respectively. Both need an imported Apple SDK. Linking,
framework packaging and signing for iOS remain unverified.

## Binary preview

Windows x64 and Linux x64 passed the Python checks. Windows x86 passed
a C# JOIN smoke test. Linux needs glibc 2.34 or newer, libgcc_s, libm and zlib.
The Android and macOS binaries were cross-linked and checked for the seven
C exports only. They have not been tested on devices. macOS binaries have
not been signed with a Developer ID or notarized.

From an extracted archive on Windows, Linux or macOS, pass the library path
to Python, for example `python3 check.py ./libTeeBISQL.so`. Keep the examples
directory next to check.py. On Android use the library under the matching
ABI directory in your app's jniLibs folder.

The wrapper and the TeeBI engine each carry their own MIT license.
