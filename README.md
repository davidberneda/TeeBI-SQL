# TeeBI-SQL

Query CSV, JSON, Excel and other files with SQL inside your app. TeeBI-SQL runs in memory with a single minimal shared library (6MB on Windows x64). No database server required.

[Python](examples/sales.py) · [JavaScript (Node.js)](examples/sales.cjs) · [C#](examples/Sales.cs) · [Delphi / Free Pascal](examples/Pascal/) · [C](examples/sales.c) · [C++](examples/sales.cpp) · [Rust](examples/sales.rs) · [Java](examples/Sales.java) · [Kotlin](examples/Sales.kt) · [Swift](examples/sales.swift) · [Dart / Flutter](examples/sales.dart) · [PHP](examples/sales.php)

[Try it online](https://berneda.com/teebi-sql/) · [Install](packages/README.md) · [Download](https://github.com/davidberneda/TeeBI-SQL/releases) · [File formats](docs/files.md)

**Packages** · [npm](https://www.npmjs.com/package/teebi-sql) · [NuGet](https://www.nuget.org/packages/TeeBI.Sql/) · [PyPI](https://pypi.org/project/teebi-sql/) · [Homebrew](https://github.com/davidberneda/homebrew-teebi) · [Debian / Ubuntu](https://berneda.com/teebi-sql/apt/)

### Sum sales by country

```sql
SELECT Country, SUM(Amount) AS Total
FROM 'sales.csv'
GROUP BY Country;
```

With [sales.csv](examples/sales.csv), the UK totals 30 and the US totals 1.

### Query application data ([v0.7 prototype](examples/bindings/))

```sql
SELECT Text, COUNT(*) AS N FROM @Memo1.Lines GROUP BY Text;
```

### Join a CSV file with JSON

```sql
SELECT c.Name, SUM(o.Amount) AS Total
FROM 'orders.csv' o
JOIN 'customers.json' c ON o.CustomerID = c.ID
GROUP BY c.Name
ORDER BY c.Name;
```

[orders.csv](examples/orders.csv) + [customers.json](examples/customers.json) → Ada 15, Leo 30.

### Get a total for each file in a folder

```sql
SELECT _filename, SUM(Amount) AS Total
FROM '*.csv'
GROUP BY _filename;
```

In the sample folder, `orders.csv` totals 145 and `sales.csv` totals 31.

### Pivot monthly sales by year

```sql
SELECT SUM(Amount) AS Total FROM MonthlySales
GROUP BY SalesMonth, SalesYear COLUMNS;
```

[Run the full example](examples/pivot.sql) to create the table. Each year becomes a column.

Run the file queries from [examples/](examples/README.md) with trusted files and SQL.

### What's new in [v0.6.0 preview](https://github.com/davidberneda/TeeBI-SQL/releases/tag/v0.6.0)

Compared with v0.5, v0.6 speeds up counts, grouping, joins and top-N queries. It also fixes SQL operator precedence and preserves large integers when reading CSV files.

[API](docs/api.md) · [Build](docs/build.md) · [Benchmarks](benchmarks/BENCHMARKS.md) · [v0.7 roadmap](docs/roadmap.md) · [MIT license](LICENSE)
