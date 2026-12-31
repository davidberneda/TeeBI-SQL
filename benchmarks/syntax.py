"""Run identical SQL on the seeded CSV workload. Pass a Win64 TeeBI-SQL DLL."""
import csv
import ctypes as c
import hashlib
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time

from run import DATA, ZONES, GROUP, FILTER, JOIN, generate

CASES = {
    "count": "SELECT COUNT(*) FROM orders",
    "sum": "SELECT SUM(amount) FROM orders",
    "min_max": "SELECT MIN(amount), MAX(amount) FROM orders",
    "filter": FILTER,
    "between": "SELECT COUNT(*) FROM orders WHERE amount BETWEEN 300 AND 499",
    "and": "SELECT SUM(amount) FROM orders WHERE region = 'R07' AND amount >= 500",
    "like": "SELECT COUNT(*) FROM orders WHERE region LIKE 'R1%'",
    "distinct": "SELECT DISTINCT region FROM orders ORDER BY region",
    "top10": "SELECT amount FROM orders ORDER BY amount DESC LIMIT 10",
    "group20": GROUP,
    "group1000": "SELECT amount, COUNT(*) AS n FROM orders GROUP BY amount ORDER BY amount",
    "having": "SELECT region, SUM(amount) AS total FROM orders GROUP BY region HAVING SUM(amount) > 25000000 ORDER BY region",
    "join_count": "SELECT COUNT(*) FROM orders o JOIN zones d ON o.region = d.code",
    "join_sum": JOIN,
    "join_where": JOIN.replace("GROUP BY", "WHERE o.amount >= 950 GROUP BY"),
}
ENGINES = ["SQLite", "TeeBI-SQL", "DuckDB", "Polars"]


def connect(engine, dll, import_times=None):
    tables = {"orders": DATA, "zones": ZONES}
    if engine == "SQLite":
        import sqlite3
        db = sqlite3.connect(":memory:")
        for table, fields in zip(tables, ["region TEXT, amount INTEGER", "code TEXT, zone TEXT"]):
            db.execute(f"CREATE TABLE {table} ({fields})")
            with tables[table].open() as stream:
                next(stream)
                db.executemany(f"INSERT INTO {table} VALUES (?,?)", csv.reader(stream))
        db.commit()
        return sqlite3.sqlite_version, lambda sql: db.execute(sql).fetchall(), db.close
    if engine == "DuckDB":
        import duckdb
        db = duckdb.connect()
        for table, path in tables.items():
            db.execute(f"CREATE TABLE {table} AS SELECT * FROM read_csv_auto(?, header=true)", [str(path)])
        return duckdb.__version__, lambda sql: db.execute(sql).fetchall(), db.close
    if engine == "Polars":
        import polars as pl
        ctx = pl.SQLContext(**{k: pl.read_csv(v) for k, v in tables.items()})
        return pl.__version__, lambda sql: ctx.execute(sql, eager=True).rows(), lambda: None

    lib = c.CDLL(str(Path(dll).resolve()))
    ptr, text = c.c_void_p, c.c_char_p
    lib.teebi_open.restype = ptr
    lib.teebi_import.argtypes = [ptr, text, text]
    lib.teebi_query.argtypes = [ptr, text]
    lib.teebi_query.restype = ptr
    lib.teebi_error.argtypes = [ptr]
    lib.teebi_error.restype = text
    lib.teebi_free.argtypes = lib.teebi_close.argtypes = [ptr]
    lib.teebi_free.restype = lib.teebi_close.restype = None
    db = lib.teebi_open()
    if not db:
        raise RuntimeError("Cannot create session")
    start = time.perf_counter_ns()
    for name, path in tables.items():
        if lib.teebi_import(db, name.encode(), str(path).encode()):
            raise ValueError(lib.teebi_error(db))
    if import_times is not None:
        import_times.append((time.perf_counter_ns() - start) / 1e6)

    def execute(sql):
        result = lib.teebi_query(db, sql.encode())
        if not result:
            raise ValueError(lib.teebi_error(db))
        try:
            return json.loads(c.string_at(result))[0]["rows"]
        finally:
            lib.teebi_free(result)

    return hashlib.sha256(Path(dll).read_bytes()).hexdigest(), execute, lambda: lib.teebi_close(db)


def trial(engine, dll):
    version, query, close = connect(engine, dll)
    results = {}
    try:
        for name, sql in CASES.items():
            try:
                rows = query(sql)
                times = []
                for _ in range(5):
                    start = time.perf_counter_ns()
                    actual = query(sql)
                    times.append((time.perf_counter_ns()-start)/1e6)
                    if actual != rows:
                        raise RuntimeError("Unstable output")
                results[name] = [rows, statistics.median(times)]
            except Exception as exc:
                results[name] = [None, str(exc)[:180]]
    finally:
        close()
    return dict(engine=engine, version=version, results=results)


def main(dll):
    generate()
    report = dict(python=platform.python_version(), system=platform.platform(), sql=CASES, trials=[])
    reference = {}
    for i in range(3):
        for engine in ENGINES[i:] + ENGINES[:i]:
            run = json.loads(subprocess.check_output([sys.executable, __file__, dll, engine]))
            for name, (rows, ms) in run["results"].items():
                if i == 0 and engine == "SQLite":
                    if rows is None:
                        raise RuntimeError(ms)
                    reference[name] = rows
                if rows != reference[name]:
                    ms = "Output mismatch" if rows is not None else ms
                    print(engine, name, ms, flush=True)
                run["results"][name] = ms
            report["trials"].append(run)
            print(i, engine, flush=True)
    Path(__file__).with_name("syntax.json").write_text(json.dumps(report, indent=2)+"\n")
    for name in CASES:
        values = []
        for engine in ENGINES:
            times = [r["results"][name] for r in report["trials"] if r["engine"] == engine]
            values.append(round(statistics.median(times), 3) if all(isinstance(t,float) for t in times) else "N/A")
        print(name, *values)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        print(json.dumps(trial(sys.argv[2], sys.argv[1])))
    else:
        main(sys.argv[1])
