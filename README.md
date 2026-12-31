# TeeBI-SQL

Query files with SQL inside your application. One shared library, no database server. [See input and output formats](docs/files.md).

[Live demo](https://berneda.com/teebi-sql/) · [Benchmarks](BENCHMARKS.md) · [Install Python, Node.js or .NET](packages/README.md) · [Download](https://github.com/davidberneda/TeeBI-SQL/releases) · [Conformity and Benchmarks](https://github.com/Steema/TeeBI/blob/master/SQL.md) · [MIT license](LICENSE)

```sql
SELECT c.Name, SUM(s.Amount) AS Total
FROM 'orders.csv' s
JOIN 'customers.json' c ON s.CustomerID = c.ID
GROUP BY c.Name
ORDER BY c.Name;
```

[Try this query](examples/join.sql) with [orders.csv](examples/orders.csv) and [customers.json](examples/customers.json). Ada totals 15 and Leo totals 30.

## Examples by language

[Python](examples/sales.py) · [C](examples/sales.c) · [C++](examples/sales.cpp) · [C#](examples/Sales.cs) · [Delphi](examples/Sales.dpr) · [Rust](examples/sales.rs)

[Java](examples/Sales.java) · [Kotlin](examples/Sales.kt) · [Swift](examples/sales.swift) · [Dart / Flutter](examples/sales.dart) · [Node.js](examples/sales.cjs) · [PHP](examples/sales.php)

[Run the examples](examples/README.md) · [Query files](docs/files.md) · [API reference](docs/api.md) · [Build and platforms](docs/build.md)
