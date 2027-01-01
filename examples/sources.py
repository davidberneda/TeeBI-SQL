"""Compare a local file pattern with the same files in a ZIP."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

from sales import query

sql = Path("sources.sql").read_text()
local = json.loads(query(sql))
with TemporaryDirectory() as folder:
    archive = Path(folder) / "reports.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as output:
        for path in Path(".").glob("*.csv"):
            output.write(path, "monthly/" + path.name)
    source = archive.as_posix().replace("'", "''") + "/**/*.csv"
    packed = json.loads(query(sql.replace("*.csv", source)))
    assert local == packed
    print(packed[0]["rows"])
