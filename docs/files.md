# Querying files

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

Run [combine.sql](../examples/combine.sql) in a fresh session with the working
directory set to [examples](../examples). The two INSERT statements append rows
from files with matching columns. The final query returns UK with 33 and US
with 1. This example also runs in TeeBI's SQLScript command-line tool.

## Join two files

Run [join.sql](../examples/join.sql) from the examples directory.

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
