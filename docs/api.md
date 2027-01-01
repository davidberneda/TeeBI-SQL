# C API

See [teebi_sql.h](../teebi_sql.h) for the C ABI and [check.py](../tests/check.py)
for a working Python ctypes example. Windows callers can load the exports
by name with LoadLibrary and GetProcAddress.

- teebi_open creates an isolated in-memory session. teebi_close releases it.
- teebi_import loads a [supported file](files.md) as a read-only table until close.
  Use a simple SQL identifier. Duplicate names fail.
- teebi_query runs a UTF-8 script. CREATE TABLE and changes to those tables
  persist across calls. Statements before an error are not rolled back.
  The buffered JSON array contains one object per SELECT, or [] for no results.
  Dates use ISO text. Missing and non-finite values become null.
- teebi_query_format takes a session, SQL and a format name. It returns a
  NUL-terminated UTF-8 string or NULL on error. Use one result set except
  for JSON, which works exactly like teebi_query.
- teebi_free releases a query result. Never free the borrowed teebi_error text.
- teebi_export writes one result set to a file, replacing its
  contents. The extension selects the format. Import and export return zero
  on success. A failed query returns NULL. Read teebi_error immediately.

Serialize calls within the process. See [SQL conformance and benchmarks](https://github.com/Steema/TeeBI/blob/master/SQL.md)
for the underlying engine.

## Choose a result format

The new function and file formats require v0.2.0 or later.
See [formats.py](../examples/formats.py) for a complete example.

```c
const char *sql = "SELECT Country, SUM(Amount) AS Total FROM 'orders.xml' GROUP BY Country";
char *result = teebi_query_format(db, sql, "md");
if (result) {
    puts(result);
    teebi_free(result);
} else {
    fprintf(stderr, "%s\n", teebi_error(db));
}
if (teebi_export(db, sql, "totals.xlsx") != 0)
    fprintf(stderr, "%s\n", teebi_error(db));
```

Delphi callers can use TSQLScript.QueryJSON(SQL), QueryText(SQL, 'md')
and ExportFile(SQL, 'totals.xlsx') directly on a session.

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
