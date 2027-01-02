# Query application data with @ (v0.7 prototype)

Build the current library and wrappers together. The published v0.6 packages
do not provide this API. Use the TeeBI engine checkout with
`TSQLParser.VariableExpression` in `BI.SQL.pas`. See [build instructions](../../docs/build.md).

Each example runs independently. The console examples total 10 and 20 to get 30.
Run the commands from the repository root.

| Client | Example | How to run |
| --- | --- | --- |
| Delphi VCL | [MemoSQL.dpr](MemoSQL.dpr) | Add `examples/Pascal` to the search path and put the matching DLL beside the EXE. Edit the memo and click **Count lines**. |
| Delphi / FPC | [Sales.dpr](Sales.dpr) | Use the same search path. With FPC on Linux use `fpc -Fuexamples/Pascal -Flbuild/linux64-fpc examples/bindings/Sales.dpr` and `LD_LIBRARY_PATH=build/linux64-fpc examples/bindings/Sales`. |
| C | [sales.c](sales.c) | `gcc -I. examples/bindings/sales.c -Lbuild/linux64 -lTeeBISQL -o build/sales` then `LD_LIBRARY_PATH=build/linux64 build/sales`. |
| Python | [sales.py](sales.py) | Put [__init__.py](../../packages/python/__init__.py) and the library in a `teebi` package on PYTHONPATH. Run `python examples/bindings/sales.py`. |
| Node.js | [sales.cjs](sales.cjs) | Put the library beside [index.cjs](../../packages/node/index.cjs), install that local package with `npm install --no-save ./packages/node` and run `node examples/bindings/sales.cjs`. |
| C# | [Sales.cs](Sales.cs) | Use it as Program.cs in a .NET 8 console project with [Sql.cs](../../packages/dotnet/Sql.cs). Put the library beside the built assembly. |

## Pascal

```pascal
SQL := TTeeBISQL.Create(Self);
try
  SQL.Bind('Employees', Employees);
  Output.Text := SQL.Query('SELECT * FROM @Memo1.Lines', 'csv');
  Output.Text := SQL.Query('SELECT Name FROM @Employees WHERE Salary > 3000', 'csv');
finally
  SQL.Free;
end;
```

Use `TTeeBISQL.Create` without an argument for explicit bindings alone.
Local variables require a binding. A bound root takes precedence over a component,
field or property of the optional context. Bind again to replace it or call
`SQL.Unbind('Employees')` to remove it. Only use trusted SQL. Reading a property
can run its getter. Use a narrow context to limit exposure.

- `SELECT Value FROM @Edit1.Text` returns one row, even for an empty string.
  Bind a local string with `SQL.Bind<string>('Message', Message)`.
- `TStrings` yields one-based `LineNo` and `Text`, including empty lines.
- Bind an array with `SQL.Bind<TAmounts>('Amounts', Amounts)` where
  `TAmounts = array of Integer`. Scalars use the column `Value`. Dynamic arrays
  retain the current array reference. Rebind after resizing or reassigning it.
- Delphi reads public and published fields and readable properties of flat
  records and objects. Collections with readable `Count` and indexed `Items[Integer]`
  include `TList<T>` and `TObjectList<T>`.
- FPC 3.2.2 reads published properties. Use arrays of objects or
  `SQL.BindList<TEmployee>('Employees', Employees)` for typed lists.
  Record fields require Delphi extended RTTI. A nil object row yields SQL NULLs.
- Components registered directly as context or binding notify the client on
  destruction. Other objects are borrowed. Unbind them before freeing them or
  destroy the client first. Keep referenced children alive during each query.
- Each statement reads a source once, even in a self join. The next statement
  sees changes. Missing sources and invalid properties raise exceptions.

## Variables in expressions

```sql
SELECT * FROM @Employees WHERE Name = @Edit1.Text
```

```sql
SELECT Name, Salary * @Factor AS Adjusted
FROM @Employees
WHERE Name IN (@ListBox1.Items)
```

With a form context, bind `Employees` and `SQL.Bind<Double>('Factor', 1.05)`.
Each distinct path is read once per statement. A single cell becomes a typed
constant. SQL never interprets the contents of a string as query text.
An unknown path or a list in a scalar position raises an error.

`IN` and `NOT IN` accept a single column or the designated list column of a
multi-column source. For `TStrings` this is `Text`, including all items, regardless
of selection. An empty list matches nothing. A missing value follows the same
NULL rules as a literal list. C callbacks can use `teebi_list_column` to designate
the value column. Use quotes for literal strings such as `'@Parametre'`.

## Other clients

Python and Node accept scalar variables and arrays of scalar values or flat rows with consistent
keys. Empty untyped arrays have one `Value` column. C# accepts a dictionary of
scalars and enumerables. Columns use signed 64-bit integers, doubles, text, booleans or
dates, with a separate null mask. Decimal values use double precision.
JavaScript dates use UTC. In C, see [teebi_sql.h](../../teebi_sql.h) for the
synchronous resolver contract. Never re-enter the session from a callback.

```sql
SELECT p.Name, SUM(o.Amount) AS Total
FROM @People p JOIN 'orders.csv' o ON p.ID = o.CustomerID
GROUP BY p.Name
```

## Validation

Build [Bindings.dpr](../../tests/Bindings.dpr) with the same Pascal search
path. Run `python tests/bindings.py build/Win64/TeeBISQL.dll --bench` or
substitute the path to the matching library. The optional benchmark times
three seconds of repeated sums over 100,000 Python integers. The source time
includes conversion and the native column copy. The remainder includes SQL,
result handling and cleanup.
