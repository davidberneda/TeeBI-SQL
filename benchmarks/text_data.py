"""Generate deterministic text workloads for the optional IndexBench dataset argument."""
from pathlib import Path
import random

folder = Path("build/measure")
folder.mkdir(exist_ok=True, parents=True)
rng = random.Random(9217)
for name, count, make in [
    ("short", 20, lambda i: f"R{i:02}"),
    ("medium", 1000, lambda i: f"item{i-500}"),
    ("long", 10000, lambda i: f"Area-{i%101:03}/Department-{i%47:02}/Customer-{i:08}"),
    ("miss", 1000, lambda i: f"Class-{i:06}"),
]:
    keys = [make(i) for i in range(count)]
    with (folder / f"{name}dim.csv").open("w", newline="") as out:
        out.write("code,zone\n")
        for i, key in enumerate(keys):
            out.write(f"{key},Z{i%4}\n")
    with (folder / f"{name}facts.csv").open("w", newline="") as out:
        out.write("labelkey,amount\n")
        choices = keys + ([make(i + count) for i in range(count)] if name == "miss" else [])
        for _ in range(1_000_000):
            out.write(f"{rng.choice(choices)},{rng.randrange(1,1001)}\n")
