"""Run with python check.py after Build.ps1."""
import ctypes as c
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import sys

root = Path(__file__).resolve().parent
if sys.platform == "win32":
    platform = f"Win{8 * c.sizeof(c.c_void_p)}"
    filename = "TeeBISQL.dll"
elif sys.platform == "darwin":
    import platform as host
    platform = "osxarm64" if host.machine() == "arm64" else "osx64"
    filename = "libTeeBISQL.dylib"
else:
    platform, filename = "linux64", "libTeeBISQL.so"

path = Path(sys.argv[1]).resolve() if __name__ == "__main__" and len(sys.argv) > 1 else root / "build" / platform / filename
lib = c.CDLL(str(path))
ptr, text = c.c_void_p, c.c_char_p


def bind(name, result, *args):
    fn = getattr(lib, "teebi_" + name)
    fn.restype, fn.argtypes = result, args
    return fn


open_db = bind("open", ptr)
close = bind("close", None, ptr)
load = bind("import", c.c_int, ptr, text, text)
query = bind("query", ptr, ptr, text)
export = bind("export", c.c_int, ptr, text, text)
error = bind("error", text, ptr)
free = bind("free", None, ptr)


def run(db, sql):
    result = query(db, sql.encode())
    if not result:
        raise ValueError(error(db).decode())
    try:
        return json.loads(c.string_at(result))
    finally:
        free(result)


def check(folder):
    db, other = open_db(), open_db()
    assert db and other
    try:
        sales = folder / "sales data.csv"
        sales.write_text("Country,Amount\nUK,10\nUK,20\nUS,1\n", encoding="utf-8")
        people = folder / "customers.json"
        people.write_text('[{"ID":1,"Name":"Ada"}]', encoding="utf-8")
        sql = "select Country,sum(Amount) as total from '{}' group by Country"
        path = str(sales).replace("'", "''")
        assert sorted(run(db, sql.format(path))[0]["rows"]) == [["UK", 30], ["US", 1]]
        assert run(db, f"select Name from '{people}'")[0]["rows"] == [["Ada"]]
        assert load(db, b"Sales", str(sales).encode()) == 0, error(db)
        assert load(db, b"Sales", str(sales).encode()) != 0 and error(db)
        sales.unlink()
        assert run(db, "select sum(Amount) from Sales")[0]["rows"] == [[31]]
        assert not query(other, b"select * from Sales") and error(other)
        assert not query(db, b"select * from 'missing.csv'") and error(db)
        assert run(db, "create table t (id integer, label text);") == []
        assert run(db, """insert into t values(1,'Lleó "A"'),(2,NULL);
                          select * from t order by id; select sum(id) as total from t""") == [
            {"columns": ["id", "label"], "rows": [[1, 'Lleó "A"'], [2, None]]},
            {"columns": ["total"], "rows": [[3]]}]
        for ext in ("csv", "json"):
            dest = folder / ("copy." + ext)
            assert export(db, b"select * from Sales", str(dest).encode()) == 0, error(db)
            assert run(db, f"select sum(Amount) from '{dest}'")[0]["rows"] == [[31]]
    finally:
        close(other)
        close(db)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        check(Path(tmp))
    import os
    examples = Path(__file__).resolve().parent / "examples"
    original = Path.cwd()
    db = open_db()
    try:
        os.chdir(examples)
        joined = run(db, Path("join.sql").read_text())
        assert joined == [{"columns": ["Name", "Total"], "rows": [["Ada", 15], ["Leo", 30]]}], joined
        results = run(db, Path("combine.sql").read_text())
        assert results == [{"columns": ["Country", "total"], "rows": [["UK", 33], ["US", 1]]}]
    finally:
        os.chdir(original)
        close(db)
    print(platform, "OK")
