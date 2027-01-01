# TeeBI-SQL

Query files with SQL inside your application. One shared library, no database server. [See input and output formats](docs/files.md).

[Live demo](https://berneda.com/teebi-sql/) · [Benchmarks](BENCHMARKS.md) · [Package examples](packages/README.md) · [Download](https://github.com/davidberneda/TeeBI-SQL/releases) · [Conformity and Benchmarks](https://github.com/Steema/TeeBI/blob/master/SQL.md) · [MIT license](LICENSE)

## New in [v0.4.0 preview](https://github.com/davidberneda/TeeBI-SQL/releases/tag/v0.4.0)

Query a folder, a file pattern, a ZIP member or an HTTP(S) download.
Use the [two-file demo](examples/sources.sql) in the examples directory.

```sql
SELECT _filename, SUM(Amount) AS Total
FROM '*.csv'
GROUP BY _filename
ORDER BY _filename
```

Columns align by name. Missing values become NULL. See [source rules and
limits](docs/files.md), [Python ZIP demo](examples/sources.py) and
[direct Pascal parser](examples/Pascal/QuerySources.dpr). Only run trusted
SQL with trusted inputs. The public playground accepts fixed samples only.

## Native downloads

[Linux x64 · Delphi](https://github.com/davidberneda/TeeBI-SQL/releases/download/v0.4.0/TeeBI-SQL-0.4.0-linux-x64.zip) · [Linux x64 · Free Pascal](https://github.com/davidberneda/TeeBI-SQL/releases/download/v0.4.0/TeeBI-SQL-0.4.0-linux-x64-fpc.zip) · [Android FireMonkey example](examples/FireMonkey/) · [Compiler benchmarks](benchmarks/compilers.md)

## Install a preview

Use the release downloads for v0.4.0. Package registries and APT may still serve earlier builds.

Python, Node.js and .NET packages include the native engine for Windows x64 and Linux x64.

| Platform or runtime | Install |
| --- | --- |
| [Python 3.9+](https://pypi.org/project/teebi-sql/) | `python -m pip install --pre teebi-sql` |
| [Node.js 20+](https://www.npmjs.com/package/teebi-sql) | `npm install teebi-sql@next` |
| [.NET 8+](https://www.nuget.org/packages/TeeBI.Sql/) | `dotnet add package TeeBI.Sql --prerelease` |
| [Homebrew](https://github.com/davidberneda/homebrew-teebi) · macOS or Linux x64 | `brew install davidberneda/teebi/teebi-sql` |
| Windows x64 | [Download the native ZIP](https://github.com/davidberneda/TeeBI-SQL/releases/download/v0.4.0/TeeBI-SQL-0.4.0-windows-x64.zip) |
| Debian / Ubuntu amd64 | [Download the Linux .deb](https://berneda.com/teebi-sql/apt/teebi-sql_0.4.0~rc1-1_amd64.deb) · [Optional APT updates](https://berneda.com/teebi-sql/apt/#updates) |

From the download directory, run `sudo apt install ./teebi-sql_0.4.0~rc1-1_amd64.deb`. No extra repository is needed.

Read [INI, YAML and TOML files](docs/files.md#query-configuration-files) directly with `FROM` or `teebi_import`.

## Join CSV and JSON

```sql
SELECT c.Name, SUM(s.Amount) AS Total
FROM 'orders.csv' s
JOIN 'customers.json' c ON s.CustomerID = c.ID
GROUP BY c.Name
ORDER BY c.Name;
```

[Try this query](examples/join.sql) with [orders.csv](examples/orders.csv) and [customers.json](examples/customers.json). Ada totals 15 and Leo totals 30.

## Examples by language

[Delphi / Free Pascal demo](examples/Pascal/QuerySales.dpr) · [TTeeBISQL class](examples/Pascal/TeeBISQL.Client.pas) · [Download Pascal demo](https://github.com/davidberneda/TeeBI-SQL/releases/download/v0.4.0/TeeBI-SQL-0.4.0-Pascal-demo.zip) · [Build instructions](examples/Pascal/)

[Python](examples/sales.py) · [C](examples/sales.c) · [C++](examples/sales.cpp) · [C#](examples/Sales.cs) · [Delphi C API](examples/Sales.dpr) · [Rust](examples/sales.rs)

[Java](examples/Sales.java) · [Kotlin](examples/Sales.kt) · [Swift](examples/sales.swift) · [Dart / Flutter](examples/sales.dart) · [Node.js](examples/sales.cjs) · [PHP](examples/sales.php)

[Run the examples](examples/README.md) · [Query files](docs/files.md) · [API reference](docs/api.md) · [Build and platforms](docs/build.md)
