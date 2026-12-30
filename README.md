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
- teebi_import loads a CSV or JSON file as a read-only table until close.
  Use a simple SQL identifier. Duplicate names fail.
- teebi_query runs a UTF-8 script. CREATE TABLE and changes to those tables
  persist across calls. Statements before an error are not rolled back.
  The buffered JSON array contains one object per SELECT, or [] for no results.
  Dates use ISO text. Missing and non-finite values become null.
- teebi_free releases a query result. Never free the borrowed teebi_error text.
- teebi_export writes one result set to a CSV or JSON file, replacing its
  contents. The extension selects the format. Import and export return zero
  on success. A failed query returns NULL. Read teebi_error immediately.

Serialize calls within the process. SQL JOIN with table aliases is not
supported in this preview. See [SQL conformance and benchmarks](https://github.com/Steema/TeeBI/blob/master/SQL.md)
for the underlying engine.

## Build from source

Use Delphi 13 command-line compilers on Windows. The default layout has BI
and TeeBI-SQL as sibling checkouts. Tested with [TeeBI 46839b4](https://github.com/Steema/TeeBI/commit/46839b44cb0a037b24c513ec09e36f1d676109cc). The TeeBI checkout must include the
session and file-source changes in sources/BI.SQL.Script.pas (Run, ImportFile
and LocalOnly). The build uses its sources directly.

```powershell
.\Build.ps1 -TeeBI C:\GitHub\BI
python check.py
```

The DLLs are written to build/Win32 and build/Win64. Python selects the
matching architecture. Other platforms and language bindings are planned.
The MIT license covers this wrapper. The separately maintained TeeBI engine
has its own licensing terms.
