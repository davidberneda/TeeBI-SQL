# Delphi and Free Pascal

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
