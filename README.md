# TeeBI-SQL

Query CSV, JSON, Excel and other files with SQL inside your app. TeeBI-SQL runs in memory as a shared library, without a database server.

[Try it online](https://berneda.com/teebi-sql/) · [Install](packages/README.md) · [Download](https://github.com/davidberneda/TeeBI-SQL/releases) · [File formats](docs/files.md)

### Sum sales by country

```sql
SELECT Country, SUM(Amount) AS Total
FROM 'sales.csv'
GROUP BY Country;
```

With [sales.csv](examples/sales.csv), the UK totals 30 and the US totals 1.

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

Run these queries from [examples/](examples/README.md) with trusted files and SQL. You can also [pivot sales by year](examples/pivot.sql) or [select an Excel worksheet](examples/worksheet.sql).

### Coming in v0.6

Compared with v0.5, v0.6 speeds up counts, grouping, joins and top-N queries. It also fixes SQL operator precedence and preserves large integers when reading CSV files.

[API](docs/api.md) · [Build](docs/build.md) · [Benchmarks](benchmarks/BENCHMARKS.md) · [MIT license](LICENSE)
