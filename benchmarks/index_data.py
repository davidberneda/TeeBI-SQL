"""Create deterministic input for IndexBench.dpr in build/measure."""
import random
from pathlib import Path

folder = Path("build/measure")
folder.mkdir(exist_ok=True)
rng = random.Random(130)
header = "sparse,wide,labelkey,dense,bigkey,"
keys = [f"{i*65536},{i*4294967296+17},item{i},{i},{2**40+i}," for i in range(-500,500)]
with (folder/"dim.csv").open("w", newline="") as out:
    out.write(header+"zone\n")
    for i, key in enumerate(keys):
        out.write(f"{key}Z{i%4}\n")
with (folder/"facts.csv").open("w", newline="") as out:
    out.write(header+"category,area,amount\n")
    for _ in range(1_000_000):
        i = rng.randrange(1000)
        out.write(f"{keys[i]}{i%20},R{i//20},{rng.randrange(1,1001)}\n")
