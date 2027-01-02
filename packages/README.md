# Install TeeBI-SQL

These preview packages include the native engine for Windows x64 or Linux x64
(glibc 2.34+, libgcc_s and zlib). For manual downloads, see [GitHub Releases](https://github.com/davidberneda/TeeBI-SQL/releases).
Only execute trusted SQL. Each call creates an isolated in-memory session.
Serialize queries and avoid calling the library from multiple worker threads.

## Python 3.9+

[PyPI](https://pypi.org/project/teebi-sql/) · Import the package as `teebi`.

```sh
python -m pip install --pre teebi-sql
```

```python
import teebi

sql = "CREATE TABLE t (n INTEGER); INSERT INTO t VALUES (10),(21); SELECT SUM(n) AS total FROM t"
print(teebi.query(sql)[0]["rows"])  # [[31]]
```

## Node.js 20+

[npm](https://www.npmjs.com/package/teebi-sql) · The current version is a preview.

```sh
npm install teebi-sql@next
```

```js
const { query } = require('teebi-sql');
const sql = "CREATE TABLE t (n INTEGER); INSERT INTO t VALUES (10),(21); SELECT SUM(n) AS total FROM t";
console.log(query(sql)[0].rows);
```

Use CSV output for integers outside JavaScript's safe integer range.

## .NET 8+

Add [TeeBI.Sql from NuGet](https://www.nuget.org/packages/TeeBI.Sql/) in your project directory.

```sh
dotnet add package TeeBI.Sql --prerelease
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
x64 archives from the [release](https://github.com/davidberneda/TeeBI-SQL/releases) matching `publish/release.json`
to one directory. Run `python packages/build.py <archive-directory>` from
the repository root. The script checks the pinned SHA-256 values before
packaging. Outputs go to `build/packages`.

Maintainers can use the [distribution guide](../publish/README.md) to prepare registry releases.

## Native downloads

[Release archives](https://github.com/davidberneda/TeeBI-SQL/releases) include the libraries, examples and API documentation. See [builds and platforms](../docs/build.md) for compiler details.

On macOS or Linux x64, install with [Homebrew](https://github.com/davidberneda/homebrew-teebi) using `brew install davidberneda/teebi/teebi-sql`.

On Debian or Ubuntu amd64, see the [Debian packages and APT instructions](https://berneda.com/teebi-sql/apt/).
