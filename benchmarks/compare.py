"""Compare two Win64 builds using orders.csv and zones.csv from run.py.

python benchmarks/compare.py build/profile/before.dll build/profile/TeeBISQL.dll
"""
import ctypes as c
import json
import statistics
import sys
import time
from pathlib import Path

from run import DATA, ZONES, FILTER, GROUP, JOIN


class Engine:
    def __init__(self, path, orders=DATA, zones=ZONES):
        self.lib = lib = c.CDLL(str(Path(path).resolve()))
        ptr, text = c.c_void_p, c.c_char_p
        lib.teebi_open.restype = ptr
        lib.teebi_import.argtypes = [ptr, text, text]
        lib.teebi_query.argtypes = [ptr, text]
        lib.teebi_query.restype = ptr
        lib.teebi_error.argtypes = [ptr]
        lib.teebi_error.restype = text
        for proc in (lib.teebi_close, lib.teebi_free):
            proc.argtypes = [ptr]
            proc.restype = None
        self.db = lib.teebi_open()
        if not self.db:
            raise RuntimeError(path)
        for name, file in [(b"orders", orders), (b"zones", zones)]:
            if lib.teebi_import(self.db, name, str(file).encode()):
                raise RuntimeError(lib.teebi_error(self.db))

    def rows(self, sql):
        result = self.lib.teebi_query(self.db, sql)
        if not result:
            raise RuntimeError(self.lib.teebi_error(self.db))
        try:
            return json.loads(c.string_at(result))[0]["rows"]
        finally:
            self.lib.teebi_free(result)


def compare(engines, sql, seconds=0.5):
    query = sql.encode()
    expected = engines[0].rows(query)
    samples = [[], []]
    for i in range(6):
        for j in (i % 2, 1 - i % 2):
            engine = engines[j]
            if engine.rows(query) != expected:
                raise ValueError(sql)
            end = time.perf_counter() + seconds
            while time.perf_counter() < end:
                start = time.perf_counter()
                rows = engine.rows(query)
                samples[j].append(1000 * (time.perf_counter() - start))
                if rows != expected:
                    raise ValueError(sql)
                del rows
    a, b = map(statistics.median, samples)
    print(f"{a:.3f} -> {b:.3f} ms ({100*(b/a-1):+.1f}%)",
          list(map(len, samples)), sql, flush=True)


if __name__ == "__main__":
    before, after = sys.argv[1:]
    engines = [Engine(before), Engine(after)]
    try:
        for sql in ["SELECT SUM(amount) FROM orders", FILTER,
                    "SELECT SUM(amount*2+1) FROM orders WHERE amount >= 500",
                    "SELECT MIN(amount), MAX(amount), SUM(amount) FROM orders",
                    GROUP, "SELECT amount, COUNT(*) FROM orders GROUP BY amount ORDER BY amount",
                    JOIN]:
            compare(engines, sql)
    finally:
        for engine in engines:
            engine.lib.teebi_close(engine.db)
