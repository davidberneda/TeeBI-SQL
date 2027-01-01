"""Compare the public TeeBI restaurants sample with its JSON source."""
import json
import statistics
import sys
import time
from pathlib import Path
from collections import Counter

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tests"))
import check

samples = Path(sys.argv[1]).resolve()
lines = (samples / "mongo_restaurants.json").read_bytes().splitlines()
source = root / "build/restaurants.json"
source.write_bytes(b"[" + b",\n".join(lines) + b"]")
expected = Counter(json.loads(line)["borough"] for line in lines)
print(len(lines), expected)
times = {source: [], samples / "Restaurants.bi": []}
for i in range(8):
    for path in list(times)[::1 if i % 2 else -1]:
        db = check.open_db()
        try:
            t = time.perf_counter()
            if check.load(db, b"places", str(path).encode()):
                raise ValueError(check.error(db))
            elapsed = (time.perf_counter()-t)*1000
            rows = check.run(db, "SELECT borough, COUNT(*) AS Places FROM places GROUP BY borough ORDER BY borough")[0]["rows"]
            if dict(rows) != expected:
                raise ValueError(rows[:10])
            if i:
                times[path].append(round(elapsed, 2))
        finally:
            check.close(db)
for path, values in times.items():
    print(path.name, statistics.median(values), values)
