# Delphi and Free Pascal

## Direct parser demo

[QuerySources.dpr](QuerySources.dpr) uses TeeBI source units directly.
Add the TeeBI `sources` directory to the compiler search path. Build the
console project with Delphi or with Free Pascal in Delphi mode and the
`TEEBI_HEADLESS` define. The executable takes one quoted path and prints
tab-separated rows. From the repository root, try these commands.

```text
QuerySources "examples/orders.csv"
QuerySources "examples/*.csv"
QuerySources "sales.zip/**/*.csv"
```

The last command expects your own archive. See [file sources](../../docs/files.md)
for the matching rules. No TeeBI-SQL shared library is used by this demo.

## Shared library client

Open [QuerySales.dpr](QuerySales.dpr) or add [TeeBISQL.Client.pas](TeeBISQL.Client.pas)
to an existing desktop project. No components or TeeBI sources are required.

```pascal
DB := TTeeBISQL.Create;
try
  DB.Import('Sales', 'sales.csv');
  Writeln(DB.Query('SELECT SUM(Amount) AS Total FROM Sales'));
finally
  DB.Free;
end;
```

`Query` returns JSON by default. Pass `'csv'` or another supported format as
the second argument. Use `DB.ExportToFile('SELECT * FROM Sales', 'sales.xml')`
to write a file. Errors raise an exception. Use one session at a time.

## Run the demo

From this directory, copy [sales.csv](../sales.csv) here and extract the matching
[native library](https://github.com/davidberneda/TeeBI-SQL/releases) alongside it.

Windows x64 with Delphi and TeeBISQL.dll

```powershell
Copy-Item ../sales.csv .
dcc64 QuerySales.dpr
.\QuerySales.exe
```

Linux x64 with Free Pascal and libTeeBISQL.so

```sh
cp ../sales.csv .
fpc -Fl. QuerySales.dpr
LD_LIBRARY_PATH=. ./QuerySales
```

The demo groups three sales into two totals.

```csv
"Country","Total"
"UK",30
"US",1
```
