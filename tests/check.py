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
        numbers = folder / "wide.csv"
        numbers.write_text("wide,promoted\n-2147483647983,42\n4294967313,1099511627776\n", encoding="ascii")
        assert load(db, b"widecsv", str(numbers).encode()) == 0, error(db)
        assert run(db, "select wide,promoted from widecsv")[0]["rows"] == [
            [-2147483647983, 42], [4294967313, 1099511627776]]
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
        for expr, expected in (("Amount*2+1", 65), ("Amount*(2+1)", 93),
                               ("Amount-2-1", 22), ("Amount-(2-1)", 28)):
            assert run(db, f"select sum({expr}) from Sales")[0]["rows"] == [[expected]], expr
        assert run(db, "select Country,min(Amount-2),max(Amount*Amount),"
                       "avg(Amount+1),count(Amount*2) from Sales "
                       "group by Country order by Country")[0]["rows"] == [
                           ["UK", 8, 400, 16, 2], ["US", -1, 1, 2, 1]]
        # One intermediate exceeds Int32. Other rows still use the prepared tree.
        assert run(db, "select sum(Amount*200000000) from Sales")[0]["rows"] == [[6200000000]]
        assert run(db, "select sum(Amount*1.5) from Sales")[0]["rows"] == [[46.5]]
        assert run(db, "select Amount from Sales where Country='UK' and Amount>=15")[0]["rows"] == [[20]]
        assert run(db, "select Amount from Sales where Amount>=15 and Country='UK'")[0]["rows"] == [[20]]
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
        assert run(db, "SELECT 1") == [{"columns": ["1"], "rows": [[1]]}]
        assert run(db, "SELECT 0, 1.25, true, NULL")[0]["rows"] == [[0, 1.25, True, None]]
        assert run(db, "SELECT 2147483647,2147483648,-2147483649")[0]["rows"] == [
            [2147483647, 2147483648, -2147483649]]
        assert run(db, "SELECT 1 AS n WHERE 1=0")[0]["rows"] == []
        assert run(db, "SELECT 1 AS n FROM 'sales.csv'")[0]["rows"] == [[1]] * 3
        version = bind("version", text)().decode("ascii")
        assert version and version[0].isdigit(), version
        assert run(db, "SELECT version()") == [{"columns": ["version()"], "rows": [[version]]}]
        assert run(db, "SELECT VERSION() AS engine, 'version()' AS literal") == [
            {"columns": ["engine", "literal"], "rows": [[version, "version()"]]}]
        assert run(db, "SELECT version() AS engine FROM 'sales.csv'")[0]["rows"] == [[version]] * 3
        assert not query(db, b"SELECT version(1)")
        assert b"no arguments" in error(db)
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
        run(db, "create table counted (k integer, label text)")
        counts = "select count(*),count(k),count(label) from counted"
        assert run(db, counts)[0]["rows"] == [[0, 0, 0]]
        run(db, "insert into counted values (NULL,'A'),(2,NULL),(NULL,NULL),(4,'B')")
        assert run(db, counts)[0]["rows"] == [[4, 2, 2]]
        assert run(db, counts + " where k>=2")[0]["rows"] == [[2, 2, 1]]
        assert run(db, "select count(*),sum(k) from counted")[0]["rows"] == [[4, 6]]
        for kind, offset in (("int32", -2), ("int64", 4294967297)):
            table = "bins_" + kind
            run(db, f"""create table {table} (k {kind}, v double, n integer);
                        insert into {table} values
                        ({offset},0.5,NULL),({offset+2},1.5,2),
                        ({offset},2.5,3),({offset+2},3.5,NULL)""")
            grouped = f"select k,count(*),count(n) from {table}"
            by_key = " group by k order by k"
            assert run(db, grouped + by_key)[0]["rows"] == [[offset,2,1],[offset+2,2,1]]
            assert run(db, grouped + " where v>=1.5 and v<3.5" + by_key)[0]["rows"] == [
                [offset,1,1],[offset+2,1,1]]
            assert run(db, f"select count(n) from {table} where k>{offset}")[0]["rows"] == [[1]]
        # Rehash several times with duplicate, missing and case-sensitive keys.
        values = ",".join(f"('K{i}',{i})" for i in range(80))
        run(db, f"""create table labels (code text, seq integer);
                    insert into labels values ('K7',100),{values},('K7',101),('k7',102),(NULL,103);
                    create table probes (code text, pos integer);
                    insert into probes values ('K7',1),('unknown',2),(NULL,3),('k7',4),('K79',5)""")
        matches = run(db, "select p.pos,l.seq from probes p join labels l on p.code=l.code")
        assert matches[0]["rows"] == [[1,100],[1,7],[1,101],[4,102],[5,79]], matches
        # Repeated keys survive table growth, including empty and non-ASCII text.
        run(db, """insert into labels values ('',104),('Málaga',105),('Málaga',106);
                   insert into probes values ('',6),('Málaga',7),('Malaga',8)""")
        matches = run(db, "select p.pos,l.seq from probes p join labels l on p.code=l.code where p.pos>=6")
        assert matches[0]["rows"] == [[6,104],[7,105],[7,106]], matches
        # Equal low 32 bits must not make distinct Int64 keys compare equal.
        run(db, """create table widekeys (k int64, seq integer);
                   insert into widekeys values (1,1),(4294967297,2),(-1,3),(1,4),(NULL,5);
                   create table narrowkeys (k int32, pos integer);
                   insert into narrowkeys values (1,10),(-1,20),(NULL,30),(0,40)""")
        assert run(db, "select sum(k+1),count(k+1) from narrowkeys")[0]["rows"] == [[3,3]]
        for left, right in (("widekeys w", "narrowkeys n"), ("narrowkeys n", "widekeys w")):
            sql = f"select w.seq,n.pos from {left} join {right} on w.k=n.k order by w.seq"
            assert run(db, sql)[0]["rows"] == [[1,10],[3,20],[4,10]]
        assert run(db, "select k,sum(seq) from widekeys group by k order by k")[0]["rows"] == [
            [None,5],[-1,3],[1,5],[4294967297,2]]
        run(db, """create table densekeys (k int64, seq integer);
                   insert into densekeys values (-1,1),(1,2),(-1,3),(NULL,4)""")
        matches = run(db, "select n.pos,d.seq from narrowkeys n join densekeys d on n.k=d.k")
        assert matches[0]["rows"] == [[10,2],[20,1],[20,3]], matches
        assert run(db, "select k,sum(seq) from densekeys group by k order by k")[0]["rows"] == [
            [None,4],[-1,4],[1,2]]
        run(db, """create table readings(k int32, v double);
                   insert into readings values(1,2.5),(-1,4.0),(-1,1.5),(1,NULL),(NULL,2.0)""")
        assert run(db, "select min(v),max(v),min(k),max(k) from readings")[0]["rows"] == [[1.5,4,-1,1]]
        for tables in ("readings r join densekeys d", "densekeys d join readings r"):
            sql = f"select d.seq,r.v from {tables} on r.k=d.k where "
            for predicate, expected in [
                ("r.v between 1.0 and 3.0", [[1,1.5],[2,2.5],[3,1.5]]),
                ("d.seq>=3 and d.seq<=3", [[3,1.5],[3,4]]),
                ("d.seq>5", []),
                ("d.seq=1 or r.v=2.5", [[1,1.5],[1,4],[2,2.5]]),
            ]:
                actual = run(db, sql + predicate + " order by d.seq,r.v")[0]["rows"]
                assert actual == expected, (tables, predicate, actual)
        # Groups with no surviving matches must not appear as NULL sums.
        for tables in ("narrowkeys n join densekeys d", "densekeys d join narrowkeys n"):
            grouped = f"select n.pos,sum(d.seq) from {tables} on n.k=d.k where "
            assert run(db, grouped + "d.seq>=3 group by n.pos")[0]["rows"] == [[20,3]]
            assert run(db, grouped + "d.seq>5 group by n.pos")[0]["rows"] == []
        run(db, """create table ranks(id int32, score int64, tag text);
                   insert into ranks values(1,0,''),(2,8,'Ab'),(3,8,'ab'),(4,4,'Ab'),
                   (5,NULL,NULL),(6,2,'A_'),(7,0,''),(8,NULL,NULL)""")
        assert run(db, "select distinct score from ranks order by score")[0]["rows"] == [
            [None], [0], [2], [4], [8]]
        assert run(db, "select distinct tag from ranks order by tag limit 2")[0]["rows"] == [
            [None], [""]]
        assert run(db, "select id from ranks order by score desc,id limit 3 offset 1")[0]["rows"] == [
            [3], [4], [6]]
        assert run(db, "select id from ranks where tag like 'a_' order by id")[0]["rows"] == [
            [2], [3], [4], [6]]
        assert run(db, "select id from ranks where tag like 'A!_' escape '!'")[0]["rows"] == [[6]]
        run(db, """create table event_dates(id int,d date);
                   insert into event_dates values(1,'2024-02-29'),(2,'2025-01-01'),(3,'2025-06-30')""")
        for predicate in ("d >= '2025-01-01'", "'2025-01-01' <= d"):
            assert run(db, f"select id from event_dates where {predicate} order by id")[0]["rows"] == [[2], [3]]
        assert run(db, "select id from event_dates where d >= '2024-02-29' "
                       "and d < '2025-01-01'")[0]["rows"] == [[1]]
        results = run(db, Path("combine.sql").read_text())
        assert results == [{"columns": ["Country", "total"], "rows": [["UK", 33], ["US", 1]]}]
    finally:
        os.chdir(original)
        close(db)
    print(platform, "OK")
