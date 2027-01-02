# TeeBI-SQL for {runtime}

Run SQL directly against local files inside your application. Join orders from CSV
with customers from JSON, summarize an Excel workbook or build a pivot table.
The package includes the native engine. No database server or import step is required.

[Try SQL online](https://berneda.com/teebi-sql/) · [Supported file formats]({docs}/docs/files.md) · [Examples]({docs}/examples/README.md)

## Install

```sh
{install}
```

Use a 64-bit x86 process on Windows or Linux. Linux requires glibc 2.34+, zlib and libgcc_s.

## Sum sales by country

Save this as [sales.csv]({docs}/examples/sales.csv) in your working directory.

```csv
Country,Amount
UK,10
UK,20
US,1
```

```{language}
{example}
```

The two rows are UK with 30 and US with 1. {result}
For Markdown or XML, pass `"md"` or `"xml"` as the second argument.

## Join two files

Save [orders.csv]({docs}/examples/orders.csv) and [customers.json]({docs}/examples/customers.json)
in the same directory and replace the SQL above with this query.

```sql
SELECT c.Name, SUM(o.Amount) AS Total
FROM 'orders.csv' o
JOIN 'customers.json' c ON o.CustomerID = c.ID
GROUP BY c.Name
ORDER BY c.Name
```

The matching orders total 15 for Ada and 30 for Leo.

## Work with multiple files

For CSV files with the same columns, use a wildcard and group by the source filename.

```sql
SELECT _filename, SUM(Amount) AS Total
FROM '*.csv'
GROUP BY _filename
```

To compare monthly sales across years, use [GROUP BY ... COLUMNS]({docs}/examples/pivot.sql)
to turn each year into a separate column.

## Running queries

Each call starts a fresh in-memory session. Send related statements together in one call.
Run queries sequentially on one thread. SQL can read local files, so only run trusted SQL.

[Source code]({url}) · [Release notes]({url}/releases) · [Report an issue]({url}/issues)
