# Input and output formats

Use v0.2.0 or later for the expanded formats. The v0.1.0 binaries
read CSV, JSON and native TeeBI tables, return JSON and export CSV or JSON.

| Format | Read with FROM or teebi_import | teebi_query_format | teebi_export |
| --- | --- | --- | --- |
| Delimited text | .csv, .tsv, .txt | csv, tsv, txt | .csv, .tsv, .txt |
| INI | .ini | | |
| YAML | .yaml, .yml | | |
| TOML | .toml | | |
| JSON | .json | json | .json |
| XML | .xml | xml | .xml |
| PDF text table | .pdf | | |
| HTML table | .html, .htm | html, htm | .html, .htm |
| Markdown table | .md | md | .md |
| Excel workbook | .xlsx | | .xlsx |
| GeoJSON features | .geojson | | |
| Native TeeBI | .bi with .databi, .bidata | | .bidata |

Without a selector, use one table per file, including one populated
worksheet for Excel. GeoJSON features become rows with
property columns and geometry metadata. TXT output uses commas. TSV uses tabs.
In-memory JSON preserves the columns and rows of each result set. A JSON
file contains a single array of records for reimport. Binary formats are
file-only. The engine buffers results before writing.

## Query a PDF

The Delphi builds use TeeBI's PDF text importer. Run this query from
the examples folder to get 31 from [sales.pdf](../examples/sales.pdf).

```sql
SELECT SUM(Amount) AS Total FROM 'sales.pdf';
```

The importer selects the largest aligned block of text cells it detects.
If no table is detected it tries the extracted text as tab-separated data.
Check column names and totals against the document. Layouts with merged
cells or unusual fonts can produce unexpected results. Image-only scans
require OCR elsewhere. There is no page or table selector for PDF.
The headless Free Pascal build excludes this importer.

## Select an Excel worksheet or HTML table

The v0.5.0 preview accepts a selector after the file extension
in a local path or HTTP(S) URL. Keep the entire source in single quotes.

```sql
SELECT SUM(Amount) FROM 'report.xlsx/Last Month';
SELECT * FROM 'report.html/sales';
SELECT * FROM 'report.htm/Table2';
SELECT SUM(Amount) AS Total
FROM 'https://berneda.com/teebi-sql/samples/sales.xlsx/Sheet1';
```

- Excel uses the worksheet name. Choose a populated sheet with one
  contiguous table. Empty sheets are skipped by the importer.
- HTML uses the table's `id`, falling back to `name`. If no name matches,
  `Table1`, `Table2` and so on select tables in document order, starting at
  one. The default importer expects well-formed XML-compatible HTML.
- Names are case-insensitive. Missing or ambiguous names raise an error.
  The source metadata describes the original file, without the selector.

The existing readers import the document before selection. These formats
are unavailable in the headless Free Pascal build. Archive members with
an additional worksheet or table selector remain on the roadmap.

## Query configuration files

Each file produces one table. INI and TOML sections become rows with a
`Section` column. Keys before the first section form a separate row.
For TOML, a series of `[[products]]` tables with the same name also works.
YAML accepts a mapping or a block list of records, optionally under one
root key. Nested mapping keys become dotted column names.

Use simple scalar values on a single line. Numbers and booleans are inferred
per column. Quote identifiers such as `"001"` to preserve leading zeros.
Absent keys and YAML nulls become missing values. Column names are matched
case-insensitively. Duplicate keys in a row raise an error.

These readers cover a tabular subset. Avoid YAML anchors, aliases, tags,
flow collections, multiline values and multiple documents, and TOML arrays,
inline tables and multiple groups of array tables. Limits are 1,024 columns,
10 million table cells and 64 nested YAML mapping levels.

Save one of these examples under the corresponding filename.

**products.ini**

```ini
[monitor]
price=250
[keyboard]
price=45
```

**products.yml**

```yaml
products:
  - name: Monitor
    price: 250
  - name: Keyboard
    price: 45
```

**products.toml**

```toml
[[products]]
name="Monitor"
price=250
[[products]]
name="Keyboard"
price=45
```

Each query returns 295.

```sql
SELECT SUM(price) FROM 'products.ini';
SELECT SUM(price) FROM 'products.yml';
SELECT SUM(price) FROM 'products.toml';
```

## Query XML

Use one root with repeated records. Attributes and flat child elements
become columns. Missing fields are NULL. Nested records are unsupported.

```sql
SELECT Country, SUM(Amount) AS Total
FROM 'orders.xml'
GROUP BY Country
ORDER BY Country
```

Run [formats.py](../examples/formats.py) from the examples directory with
[orders.xml](../examples/orders.xml) and the path to your library as the
first argument. It prints the same results as CSV, XML and Markdown.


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

## Query a GZIP file (v0.5.0 preview)

```sql
SELECT SUM(Amount) FROM 'sales.csv.gz';
SELECT _filename, City FROM 'https://example.org/cities.csv.gz';
```

Use a single GZIP member with a supported table extension before `.gz`.
TeeBI decompresses it into a temporary file and uses the existing reader
for that extension. It ignores the filename stored inside the GZIP header.
For `sales.csv.gz`, `_filename` is `sales.csv`, `_extension` is `csv` and
`_archive` identifies the compressed source. Allow enough temporary disk
space for the expanded file.

## Query TAR archives (v0.5.0 preview)

The reader supports POSIX USTAR regular files and directories. Use
`.tar`, `.tar.gz` or `.tgz`. A bare archive returns supported top-level
tables. An explicit member or pattern selects which files to extract.
Compressed archives first expand to a temporary TAR file.

Run these examples from TeeBI's `sampledata` directory. Each archive
contains the original 36-row table twice, once at each directory level.

```sql
SELECT COUNT(*) FROM 'ChartXYZ.csv.gz';             -- 36
SELECT COUNT(*) FROM 'ChartXYZ.tar';                -- 36
SELECT COUNT(*) FROM 'ChartXYZ.tar/nested/ChartXYZ.csv'; -- 36
SELECT COUNT(*) FROM 'ChartXYZ.tar.gz/**/*.csv';    -- 72
```

The reader checks header checksums and entry sizes. It rejects links,
special files and extended headers such as PAX and GNU long names.
Use trusted inputs and allow space for the expanded data.

## Query folders, patterns, ZIP archives and URLs

These examples require a build with the extended TeeBI source reader.
The [native parser demo](../examples/Pascal/QuerySources.dpr) uses the same
reader as script queries and imports.

```sql
SELECT * FROM 'sales/';
SELECT * FROM 'sales/202?-*.csv';
SELECT _filename, SUM(Amount) AS Total
FROM 'sales/**/*.csv' GROUP BY _filename;
SELECT * FROM 'sales.zip/2026/orders.csv';
SELECT * FROM 'sales.zip/**/*.json';
SELECT * FROM 'https://example.org/orders.csv';
SELECT * FROM 'https://example.org/sales.zip/*.csv';
```

Folders and bare ZIPs include supported tables at the top level. Use
`*` for any sequence, `?` for one character and `**/` before the file name
to include subfolders. Matching follows the platform's mask rules. A URL
must identify a single resource with a supported extension. A ZIP member
pattern is evaluated locally after downloading the archive. HTTP directory
listing, nested archives and remote two-file .bi tables are unsupported.

Files are read in sorted path order. Rows retain duplicates. Columns align
by name, absent values become NULL and new columns are appended. Integer
widths widen to Int64 and mixed integer and floating point values to Double.
Incompatible types and empty matches raise errors. Use ORDER BY when row
order matters. Folder scans skip unsupported formats, including SQL scripts.

Plain SELECT * keeps the original schema. Name any of `_filename`, `_filepath`,
`_folder`, `_extension`, `_archive`, `_url` and `_row_number` in a query to
include source information. A physical column of the same name wins. Row
numbers restart at one per file. ZIP and TAR paths are relative to the archive root.
Unavailable values are NULL. Avoid credentials in URLs since metadata can
expose the URL.

Use trusted SQL and trusted files only. The host can access local files and
network resources. Downloads and full archive extraction use temporary disk
space with no built-in size quotas. Native applications can set
`TSQLParser.DisableRemoteFiles := True` at startup to disable HTTP and HTTPS.

After building the library, run `python tests/check.py` and `python tests/test_sources.py`.
Pass the path to the compiled QuerySources executable as the optional first
argument to test both entry points. The tests generate fixtures and serve
HTTP on loopback. Compile and run [SourceChecks.dpr](../tests/SourceChecks.dpr)
with the same settings as QuerySources for native lifetime, quoting,
provenance and remote access checks.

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

## Join XML with a Markdown table

A service sends orders in XML. A team maintains a small lookup table in a
Markdown document. Run [regions.sql](../examples/regions.sql) in the examples
directory with [orders.xml](../examples/orders.xml) and [regions.md](../examples/regions.md).

```sql
SELECT r.Region, SUM(o.Amount) AS Total
FROM 'orders.xml' o
JOIN 'regions.md' r ON o.id = r.ID
GROUP BY r.Region
ORDER BY r.Region;
```

The XML order ID comes from an attribute. The amount comes from a child
element. Both join keys are integers. Pass the query to `teebi_query_format`
with `md` to embed the result in a report, or to `teebi_export` with a
`.xlsx` path to create a workbook.

| Region | Total |
| --- | ---: |
| North | 11 |
| South | 20 |
