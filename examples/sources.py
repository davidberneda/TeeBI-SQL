"""Compare local CSV files with ZIP, TAR and GZIP sources."""
import gzip
import json
import tarfile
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
    tar_path = Path(folder) / "reports.tar.gz"
    with tarfile.open(tar_path, "w:gz", format=tarfile.USTAR_FORMAT) as tar:
        for path in Path(".").glob("*.csv"):
            tar.add(path, arcname="monthly/" + path.name)
    source = tar_path.as_posix().replace("'", "''") + "/**/*.csv"
    assert json.loads(query(sql.replace("*.csv", source))) == local
    compressed = Path(folder) / "sales.csv.gz"
    compressed.write_bytes(gzip.compress(Path("sales.csv").read_bytes()))
    path = compressed.as_posix().replace("'", "''")
    total = json.loads(query(f"SELECT SUM(Amount) FROM '{path}'"))
    assert total[0]["rows"] == [[31]]
    print(total[0]["rows"])
