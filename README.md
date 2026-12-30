# TeeBI-SQL
A lightweight, embedded, columnar SQL analytics engine. One shared library. Zero external runtime dependencies.


```c
db = teebi_open();

teebi_import(db, "Sales", "sales.csv");
teebi_import(db, "Customers", "customers.json");

result = teebi_query(db,
    "SELECT Country, SUM(Amount) "
    "FROM Sales GROUP BY Country");

printf("%s", result);

teebi_free(result);
teebi_close(db);
```

```sql
SELECT Country, SUM(Amount)
FROM 'sales.csv'
GROUP BY Country

SELECT c.Name, SUM(s.Amount)
FROM 'sales.csv' s
JOIN 'customers.json' c ON s.CustomerID = c.ID
GROUP BY c.Name
```

- A single binary (dll, lib, so)
- No installation
- No configuration
- No server
- No visual conponents
- No mandatory dependencies
- SQL as native language
- UTF-8 and JSON

Support:

- Delphi - native sources
- Python — ctypes
- C / C++ — native API
- C# — P/Invoke
- Rust — FFI
- Java / Kotlin — JNI
- Swift — C interoperability
- Dart / Flutter — dart:ffi
- Node.js — FFI
- PHP — FFI
...

[Conformity and Benchmarks](https://github.com/Steema/TeeBI/blob/master/SQL.md)
