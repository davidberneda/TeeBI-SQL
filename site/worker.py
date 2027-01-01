"""Run only fixed sample queries. Never accept SQL or file paths from clients."""
import os
import sys
from pathlib import Path
import json

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tests"))
if sys.platform == "linux":
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
    resource.setrlimit(resource.RLIMIT_CPU, (2, 2))

import check

os.chdir(root / "site/public/samples")
kind, value = sys.argv[1:]
minimum = int(value)
if minimum < 0 or minimum > 999:
    raise ValueError()
if kind == "restaurants":
    os.chdir(root / "sampledata")
    sql = f"""SELECT borough, COUNT(*) AS Places
FROM 'Restaurants.bi'
GROUP BY borough
HAVING COUNT(*) >= {minimum}
ORDER BY borough"""
elif kind == "files":
    # Only the two bundled CSVs may participate in this preset.
    files = sorted(Path.cwd().glob("*.csv"))
    if [p.name for p in files] != ["orders.csv", "sales.csv"] or any(
            p.is_symlink() or not p.is_file() for p in files):
        raise ValueError("Unexpected sample files")
    sql = f"""SELECT _filename, SUM(Amount) AS Total
FROM '*.csv'
WHERE Amount >= {minimum}
GROUP BY _filename
ORDER BY _filename"""
elif kind == "join":
    sql = f"""SELECT c.Name, SUM(s.Amount) AS Total
FROM 'orders.csv' s
JOIN 'customers.json' c ON s.CustomerID = c.ID
WHERE s.Amount >= {minimum}
GROUP BY c.Name
HAVING SUM(s.Amount) > 0
ORDER BY c.Name"""
elif kind in ("csv", "json", "xlsx", "xml"):
    sql = f"""SELECT Country, SUM(Amount) AS Total
FROM 'sales.{kind}'
WHERE Amount >= {minimum}
GROUP BY Country
HAVING SUM(Amount) > 0
ORDER BY Country"""
else:
    raise ValueError()
db = check.open_db()
if not db:
    raise RuntimeError()
try:
    print(json.dumps(check.run(db, sql)[0]))
finally:
    check.close(db)
