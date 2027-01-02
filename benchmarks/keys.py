"""Run with two DLL paths. Generate temporary CSVs with shared text and integer keys."""
import random
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from compare import Engine, compare
from run import GROUP, JOIN


def run(before, after, folder, count, kind, seconds):
    orders = folder / "orders.csv"
    zones = folder / "zones.csv"
    rng = random.Random(130)
    keys = list(range(-count // 2, count // 2))
    if kind == "text":
        keys = [f"item-{i}" for i in keys]
    elif kind == "int64":
        keys = [i + 2**40 for i in keys]
    elif kind == "sparse64":
        keys = [i * 4294967296 + 17 for i in keys]
    elif kind == "sparse32":
        keys = [i * 65536 for i in keys]
    with zones.open("w", newline="") as stream:
        stream.write("code,zone\n")
        for i, key in enumerate(keys):
            stream.write(f"{key},Z{i%4}\n")
    with orders.open("w", newline="") as stream:
        stream.write("region,amount\n")
        for _ in range(1_000_000):
            stream.write(f"{rng.choice(keys)},{rng.randrange(1,1001)}\n")
    print(kind, count, flush=True)
    engines = [Engine(path, orders, zones) for path in (before, after)]
    try:
        for query in (GROUP, JOIN):
            compare(engines, query, seconds)
    finally:
        for engine in engines:
            engine.lib.teebi_close(engine.db)


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        for size in (1000, 50000):
            for name in ("text", "int32", "int64", "sparse32", "sparse64"):
                run(sys.argv[1], sys.argv[2], Path(temp), size, name, 0.5)
