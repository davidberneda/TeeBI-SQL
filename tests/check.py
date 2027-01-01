"""Run with python tests/check.py after build/Build.ps1."""
import ctypes as c
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import sys

fpc = __name__ == "__main__" and "--fpc" in sys.argv[2:]
root = Path(__file__).resolve().parents[1]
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
query_format = bind("query_format", ptr, ptr, text, text)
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


def formatted(db, sql, fmt):
    result = query_format(db, sql.encode(), fmt.encode())
    if not result:
        raise ValueError(error(db).decode())
    try:
        return c.string_at(result).decode()
    finally:
        free(result)


def check_formats(db, folder):
    import csv
    import io
    import xml.etree.ElementTree as ET

    def source(name):
        return "'" + str(folder / name).replace("'", "''") + "'"

    xml = folder / "data.xml"
    xml.write_text('<sales>\n<row id="1"><city>Lleó &amp; BCN</city></row>\n'
                   '<row id="2"><amount>12</amount></row></sales>', encoding="utf-8")
    expected = [[1, "Lleó & BCN", None], [2, None, 12]]
    assert run(db, "select * from " + source(xml.name))[0]["rows"] == expected
    assert load(db, b"Imported", str(xml).encode()) == 0, error(db)
    assert run(db, "select * from Imported")[0]["rows"] == expected
    if not fpc:
        geo = folder / "map.geojson"
        geo.write_text('{"type":"FeatureCollection","features":[{"type":"Feature",'
                       '"properties":{"city":"Paris"},"geometry":{"type":"Point",'
                       '"coordinates":[2,48]}}]}', encoding="utf-8")
        assert run(db, "select city,Longitude,Latitude from " + source(geo.name))[0]["rows"] == [
            ["Paris", 2, 48]]
    sql = "select * from Sales"
    assert json.loads(formatted(db, sql, "json")) == run(db, sql)
    assert ET.fromstring(formatted(db, sql, "xml")).findtext("item/Amount") == "10"
    if not fpc:
        assert "<table" in formatted(db, sql, "html")
    assert "| Country |" in formatted(db, sql, "md")
    assert list(csv.reader(io.StringIO(formatted(db, sql, "TSV")), delimiter="\t"))[1] == ["UK", "10"]
    assert list(csv.reader(io.StringIO(formatted(db, "select * from t", "csv"))))[1][1] == 'Lleó "A"'
    formats = ["csv", "tsv", "txt", "json", "md", "xml", "bidata"]
    if not fpc:
        formats.extend(["html", "htm", "xlsx"])
    for fmt in formats:
        dest = folder / ("copy." + fmt)
        assert export(db, sql.encode(), str(dest).encode()) == 0, (fmt, error(db))
        assert run(db, "select sum(Amount) from " + source(dest.name))[0]["rows"] == [[31]], fmt
    assert not query_format(db, sql.encode(), b"unknown") and error(db)
    assert not query_format(db, b"select * from t;select * from Sales", b"xml") and error(db)
    assert not query_format(db, b"", b"csv") and error(db)
    before = xml.read_bytes()
    assert export(db, b"select * from t;select * from Sales", str(xml).encode()) != 0
    assert xml.read_bytes() == before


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
        check_formats(db, folder)
    finally:
        close(other)
        close(db)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        check(Path(tmp))
    import os
    examples = Path(__file__).resolve().parents[1] / "examples"
    original = Path.cwd()
    db = open_db()
    try:
        os.chdir(examples)
        if not fpc:
            assert run(db, "select City,Amount from 'sales.pdf' order by City")[0]["rows"] == [
                ["Paris", 10], ["Rome", 21]]
            assert run(db, "select sum(Amount) from 'sales.pdf'")[0]["rows"] == [[31]]
        calendar = run(db, Path("calendar-pivot.sql").read_text())[0]
        assert calendar["columns"][1:] == ["2024", "2025"], calendar
        assert calendar["rows"] == [[1, 5, 15]] + [[i, None, None] for i in range(2, 12)] + [[12, None, 30]]
        pivot = run(db, Path("pivot.sql").read_text())
        assert pivot == [{"columns": ["SalesMonth", "2024", "2025"],
                          "rows": [["Jan", 10, 15], ["Feb", 20, None]]}], pivot
        for axes in ("SalesMonth ROWS, SalesYear columns", "BI_ROWS(SalesMonth), BI_ITEMS(SalesYear)", "1, 2 COLUMNS"):
            assert run(db, f"select SalesMonth, SalesYear, sum(Amount) from MonthlySales group by {axes} order by SalesMonth desc") == pivot
        assert run(db, "select sum(Amount) as Total, count(*) as N from MonthlySales group by SalesMonth, SalesYear columns") == [
            {"columns": ["SalesMonth", "Total_2024", "Total_2025", "N_2024", "N_2025"],
             "rows": [["Feb", 20, None, 1, 0], ["Jan", 10, 15, 1, 1]]}]
        assert run(db, "select sum(Amount) from MonthlySales group by SalesMonth columns, SalesYear columns") == [
            {"columns": ["Feb_2024", "Feb_2025", "Jan_2024", "Jan_2025"], "rows": [[20, None, 10, 15]]}]
        assert run(db, """insert into MonthlySales values ('Jan', NULL, 4), ('Jan', 2026, 8);
                          select SalesMonth as M, sum(Amount) from MonthlySales group by M, SalesYear columns""") == [
            {"columns": ["M", "NULL", "2024", "2025", "2026"], "rows": [["Feb", None, 20, None, None], ["Jan", 4, 10, 15, 8]]}]
        assert not query(db, b"select sum(Amount) from MonthlySales group by SalesYear columns rows")
        assert not query(db, b"select sum(Amount) from MonthlySales group by SalesYear columns having sum(Amount)>10")
        grouped = run(db, "select Country,sum(Amount) from 'orders.xml' group by Country order by Country")
        assert grouped[0]["rows"] == [["UK", 30], ["US", 1]], grouped
        joined = run(db, Path("join.sql").read_text())
        assert joined == [{"columns": ["Name", "Total"], "rows": [["Ada", 15], ["Leo", 30]]}], joined
        results = run(db, Path("combine.sql").read_text())
        assert results == [{"columns": ["Country", "total"], "rows": [["UK", 33], ["US", 1]]}]
    finally:
        os.chdir(original)
        close(db)
    print(platform, "OK")
