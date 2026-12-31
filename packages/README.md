# Install TeeBI-SQL

These preview packages include the native engine for Windows x64 or Linux x64
(glibc 2.34+, libgcc_s and zlib). Download directly from GitHub Releases.
Only execute trusted SQL. Each call creates an isolated in-memory session.
Serialize queries and avoid calling the library from multiple worker threads.

## Python 3.9+

Install the wheel for your platform.

Windows x64

```sh
python -m pip install https://github.com/davidberneda/TeeBI-SQL/releases/download/v0.2.0/teebi_sql-0.2.0rc1-py3-none-win_amd64.whl
```

Linux x64

```sh
python3 -m pip install https://github.com/davidberneda/TeeBI-SQL/releases/download/v0.2.0/teebi_sql-0.2.0rc1-py3-none-manylinux_2_34_x86_64.whl
```

```python
import teebi

sql = "CREATE TABLE t (n INTEGER); INSERT INTO t VALUES (10),(21); SELECT SUM(n) AS total FROM t"
print(teebi.query(sql)[0]["rows"])  # [[31]]
```

## Node.js 20+

```sh
npm install https://github.com/davidberneda/TeeBI-SQL/releases/download/v0.2.0/teebi-sql-0.2.0-preview.1.tgz
```

```js
const { query } = require('teebi-sql');
const sql = "CREATE TABLE t (n INTEGER); INSERT INTO t VALUES (10),(21); SELECT SUM(n) AS total FROM t";
console.log(query(sql)[0].rows);
```

Use CSV output for integers outside JavaScript's safe integer range.

## .NET 8+

In your project directory, create a local package source and add the reference.

```sh
mkdir packages-local
curl -fL https://github.com/davidberneda/TeeBI-SQL/releases/download/v0.2.0/TeeBI.Sql.0.2.0-preview.1.nupkg -o packages-local/TeeBI.Sql.0.2.0-preview.1.nupkg
dotnet add package TeeBI.Sql --version 0.2.0-preview.1 --source ./packages-local
```

```csharp
var sql = "CREATE TABLE t (n INTEGER); INSERT INTO t VALUES (10),(21); SELECT SUM(n) AS total FROM t";
Console.WriteLine(TeeBI.Sql.Query(sql));
```

## Query a file

Change the SQL to `SELECT SUM(Amount) AS total FROM 'sales.csv'` and put
[sales.csv](../examples/sales.csv) in your working directory. Pass "csv",
"md" or "xml" as the second argument for formatted text. The default JSON
is decoded in Python and Node.js and returned as a string in .NET.

## Build the packages

Use Python with wheel, npm and the .NET 8 SDK. Download the Windows and Linux
x64 archives from [v0.2.0](https://github.com/davidberneda/TeeBI-SQL/releases/tag/v0.2.0)
to one directory. Run `python packages/build.py <archive-directory>` from
the repository root. The script checks the pinned SHA-256 values before
packaging. Outputs go to `build/packages`.

Maintainers can use the [distribution guide](../publish/README.md) to prepare registry releases.
