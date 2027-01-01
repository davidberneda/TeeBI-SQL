"""Select a table from a local HTML report by ID or document position."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from sales import query

with TemporaryDirectory() as folder:
    report = Path(folder) / "report.html"
    report.write_text('<html><body>'
                      '<table><tr><th>Amount</th></tr><tr><td>12</td></tr></table>'
                      '<table id="sales"><tr><th>Amount</th></tr><tr><td>31</td></tr></table>'
                      '</body></html>')
    path = report.as_posix().replace("'", "''")
    for selector in ("sales", "Table2"):
        rows = json.loads(query(f"SELECT Amount FROM '{path}/{selector}'"))[0]["rows"]
        assert rows == [[31]]
        print(selector, rows)
