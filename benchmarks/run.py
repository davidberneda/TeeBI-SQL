"""Run with the published v0.6.0 Windows x64 DLL in build/Win64."""
import csv
import json
import os
import platform
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "build" / "orders.csv"
ENGINES = ["TeeBI-SQL", "DuckDB", "SQLite", "Polars", "pandas"]
GROUP = "SELECT region, SUM(amount) AS total FROM orders GROUP BY region ORDER BY region"
FILTER = "SELECT SUM(amount) AS total FROM orders WHERE amount >= 950"


ZONES = DATA.with_name("zones.csv")
JOIN = "SELECT d.zone, SUM(o.amount) AS total FROM orders o JOIN zones d ON o.region = d.code GROUP BY d.zone ORDER BY d.zone"


def measure(name):
    import psutil
    start = time.perf_counter
    t = start()
    if name == "TeeBI-SQL":
        sys.path.insert(0, str(ROOT / "tests"))
        import check
        db = check.open_db()
        assert db
        version = "0.6.0"
        ready = start()
        if check.load(db, b"orders", os.fsencode(DATA)):
            raise ValueError(check.error(db))

        def query(sql):
            return check.run(db, sql)[0]["rows"]
    elif name == "SQLite":
        import sqlite3
        version = sqlite3.sqlite_version
        db = sqlite3.connect(":memory:")
        ready = start()
        db.execute("CREATE TABLE orders (region TEXT, amount INTEGER)")
        with DATA.open(newline="") as stream:
            rows = csv.reader(stream)
            next(rows)
            db.executemany("INSERT INTO orders VALUES (?,?)", rows)
        db.commit()

        def query(sql):
            return [list(row) for row in db.execute(sql)]
    elif name == "DuckDB":
        import duckdb
        version = duckdb.__version__
        db = duckdb.connect()
        ready = start()
        db.execute("CREATE TABLE orders AS SELECT * FROM read_csv_auto('%s', header=true)" % DATA.as_posix().replace("'", "''"))

        def query(sql):
            return [list(row) for row in db.execute(sql).fetchall()]
    elif name == "pandas":
        import pandas as pd
        version = pd.__version__
        ready = start()
        frame = pd.read_csv(DATA)

        def query(sql):
            if sql == FILTER:
                return [[int(frame.loc[frame.amount >= 950, "amount"].sum())]]
            if sql == JOIN:
                joined = frame.merge(zones, left_on="region", right_on="code")
                return [[k, int(v)] for k, v in joined.groupby("zone")["amount"].sum().items()]
            return [[k, int(v)] for k, v in frame.groupby("region")["amount"].sum().items()]
    else:
        import polars as pl
        version = pl.__version__
        ready = start()
        frame = pl.read_csv(DATA)

        def query(sql):
            if sql == FILTER:
                return [[frame.filter(pl.col("amount") >= 950)["amount"].sum()]]
            if sql == JOIN:
                joined = frame.join(zones, left_on="region", right_on="code")
                return [list(row) for row in joined.group_by("zone").agg(pl.col("amount").sum()).sort("zone").rows()]
            return [list(row) for row in frame.group_by("region").agg(pl.col("amount").sum()).sort("region").rows()]

    loaded = start()
    result = dict(name=name, version=version, init=(ready-t)*1000, load=(loaded-ready)*1000)
    if name == "TeeBI-SQL":
        if check.load(db, b"zones", os.fsencode(ZONES)):
            raise ValueError(check.error(db))
    elif name == "SQLite":
        db.execute("CREATE TABLE zones(code TEXT, zone TEXT)")
        with ZONES.open() as stream:
            next(stream)
            db.executemany("INSERT INTO zones VALUES (?,?)", csv.reader(stream))
        db.commit()
    elif name == "DuckDB":
        db.execute("CREATE TABLE zones AS SELECT * FROM read_csv_auto('%s', header=true)" % ZONES.as_posix().replace("'", "''"))
    elif name == "pandas":
        zones = pd.read_csv(ZONES)
    else:
        zones = pl.read_csv(ZONES)
    for key, sql in [("group", GROUP), ("filter", FILTER), ("join", JOIN)]:
        expected = query(sql)
        elapsed = []
        for _ in range(7):
            begin = start()
            actual = query(sql)
            elapsed.append((start()-begin)*1000)
            if actual != expected:
                raise ValueError(name)
        result[key] = statistics.median(elapsed)
        result[key + "_rows"] = expected
    memory = psutil.Process().memory_info()
    result["peak"] = getattr(memory, "peak_wset", memory.rss) / 2**20
    if name == "TeeBI-SQL":
        check.close(db)
    return result


def generate():
    DATA.parent.mkdir(exist_ok=True)
    rng = random.Random(130)
    totals = {f"R{i:02}": 0 for i in range(20)}
    filtered = 0
    with DATA.open("w", newline="", encoding="ascii") as stream:
        stream.write("region,amount\n")
        for _ in range(1_000_000):
            region = f"R{rng.randrange(20):02}"
            amount = rng.randrange(1, 1001)
            totals[region] += amount
            if amount >= 950:
                filtered += amount
            stream.write(f"{region},{amount}\n")
    ZONES.write_text("code,zone\n" + "".join(f"R{i:02},Z{i%4}\n" for i in range(20)))
    joined = {f"Z{i}": sum(list(totals.values())[i::4]) for i in range(4)}
    return totals, filtered, joined


def main():
    import hashlib
    dll = ROOT / "build/Win64/TeeBISQL.dll"
    digest = hashlib.sha256(dll.read_bytes()).hexdigest()
    if digest != "3c90a4ae70ab1785ea0d43d9e49c013c7f7973837b95b7b555eaab2e8baf3277":
        raise ValueError("Expected the published v0.6.0 Windows x64 DLL")
    totals, filtered, joined = generate()
    records = []
    for trial in range(3):
        for name in ENGINES[trial:] + ENGINES[:trial]:
            raw = subprocess.check_output([sys.executable, __file__, name])
            record = json.loads(raw)
            if (dict(record.pop("join_rows")) != joined or
                    dict(record.pop("group_rows")) != totals or record.pop("filter_rows") != [[filtered]]):
                raise ValueError((name, record))
            records.append(record)
            print(record, flush=True)
    report = dict(dll_sha256=digest, python=platform.python_version(), system=platform.platform(),
                  cpu=platform.processor(), cores=os.cpu_count(), bytes=DATA.stat().st_size, runs=records)
    Path(__file__).with_name("results.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(json.dumps(measure(sys.argv[1])))
    else:
        main()
