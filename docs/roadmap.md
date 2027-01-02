# TeeBI-SQL roadmap

[v0.6.0 preview](https://github.com/davidberneda/TeeBI-SQL/releases/tag/v0.6.0) improved query performance and fixed SQL operator precedence and large CSV integers.

## v0.7 in development

- **Query application data.** [The prototype](../examples/bindings/) resolves `@variables` in FROM and JOIN using explicit bindings or an optional Pascal context. Measure conversion separately from SQL execution.
- **Identify the loaded engine.** SQL `SELECT version()` and the C API `teebi_version()` return the same version string without opening a file.
- **Speed up CSV imports.** The experimental single-threaded `TBIFastCSV` reader handles ASCII codes and small integers. In Pascal, `TSQLParser.CSVReaderMode` defaults to `Classic`. Choose `Automatic` to fall back to the classic reader or `Fast` to reject unsupported input. See the [million-row comparison](../benchmarks/FAST-CSV.md).

## v0.7 proposals

- **Read fewer files.** Use predicates such as `WHERE _filename = 'sales.csv'` before opening files when the result and schema will stay the same.
- **Read fewer archive entries.** Extract only matching ZIP members. Measure bytes read and peak memory as well as query time.

Keep Delphi XE4 and newer source compatibility. Compare Delphi and Free Pascal on Windows and Linux with assertions disabled and timed blocks of at least three seconds.

## v0.8 prototype — call application functions from SQL

The [Pascal prototype](../examples/bindings/SQLFunctions.dpr) supports Delphi and FPC through `ISQLFunctions` and `Bind`. Next, investigate binding existing Pascal functions with their original signatures, without writing an `array of TSQLValue` adapter or invoking RTTI on every row.

Reuse application logic in SQL expressions. For example, an invoice application
could supply its own tax calculation and customer validation rules.

```sql
SELECT Country, SUM(@CalculateTax(Amount, Country)) AS Tax
FROM @Invoices
WHERE @IsValidEmail(Email)
GROUP BY Country;
```

- Register scalar functions per session with `Bind`. In Delphi, also allow explicitly exposed methods on the optional `Self` context. Explicit bindings take precedence.
- Resolve each call and validate its argument and return types when preparing the expression. Support nested calls, columns, literals and `@variables` through the same parser.
- Use a common C callback with typed arguments, a typed result and explicit NULL and error handling. Prepare adapters once. Avoid per-row RTTI lookup and `Variant` conversion at the callback boundary. The existing expression evaluator may still use `Variant` internally.
- Prioritize correct, portable calls over speed. Test Delphi XE4 compatibility, FPC, session isolation, invalid signatures, NULLs and exceptions. Include independent C, Pascal, Python, Node.js and C# examples.

## Later ideas

- Reuse data within a session and invalidate it when the source changes.
- Query nested containers such as `FROM 'backup.zip/report.xlsx/January'`.
- Read tables from text database dumps without running a database engine.
