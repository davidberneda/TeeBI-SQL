"""Run against the Python wrapper and the library specified on the command line."""
import ctypes as c
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import sys
import time

root = Path(__file__).resolve().parents[1]
library = Path(sys.argv[1]).resolve()
source = root / "packages/python/__init__.py"
spec = importlib.util.spec_from_file_location("teebi", source)
teebi = importlib.util.module_from_spec(spec)
# The installed wrapper normally lives next to the library.
teebi.__file__ = str(library.parent / "__init__.py")
spec.loader.exec_module(teebi)
assert Path(teebi._lib._name).samefile(library)
query = teebi.query


def rows(sql, **sources):
    return query(sql, sources=sources)[0]["rows"]


def invalid(sql, **sources):
    try:
        query(sql, sources=sources)
    except ValueError as exc:
        assert "@" in str(exc), exc
    else:
        raise AssertionError(sql)


people = [{"ID": 1, "Name": "Anna"}, {"ID": 2, "Name": "Pau"}]
assert rows("select * from @p", P=people) == [[1, "Anna"], [2, "Pau"]]
assert rows("select * from @empty", empty=[]) == []
assert rows("select * from @x", x=[None, "", "café"]) == [[None], [""], ["café"]]
assert rows("select * from @x", x=[2**55+1, None]) == [[2**55+1], [None]]
assert rows("select * from @x", x=[True, False]) == [[True], [False]]
assert rows("select * from @x", x=[0.25, 1]) == [[0.25], [1]]
assert "2025" in str(rows("select * from @x", x=[datetime(2025, 1, 1)]))
assert rows("select Name from @p where Name = '@none'", p=people) == []
assert rows("select * from (select ID from @p)", p=people) == [[1], [2]]
invalid("select * from @p")
invalid("select * from @p", p=[{"x": 1}, {"y": 2}])
invalid("select * from @p", p=[1, "abc"])
invalid("select * from @p", p=[2**64])
orders = (root / "examples/orders.csv").as_posix()
assert rows(f"select p.Name, sum(o.Amount) as Total from @p p join '{orders}' o "
            "on p.ID=o.CustomerID group by p.Name order by p.Name", p=people) == [["Anna", 15], ["Pau", 30]]


class CountingRows(list):
    calls = 0

    def __iter__(self):
        self.calls += 1
        return super().__iter__()


data = CountingRows([1, 2])
sql = "select a.Value from @x a join @x b on a.Value=b.Value"
assert rows(sql, x=data) == [[1], [2]]
once = data.calls
data.calls = 0
query(sql + ";" + sql, sources={"x": data})
assert data.calls == once * 2
data.calls = 0
rows("select * from @x", x=data)
assert data.calls == once > 0
print(library, "bindings OK")

if "--bench" in sys.argv:
    data = list(range(100000))
    db = teebi._open()
    resolve = teebi._adapter({"x": data})
    elapsed = 0

    @teebi._resolver
    def timed(user, path, sink):
        global elapsed
        start = time.perf_counter()
        status = resolve(user, path, sink)
        elapsed += time.perf_counter() - start
        return status

    try:
        teebi._bind("set_resolver", None, c.c_void_p, teebi._resolver, c.c_void_p)(db, timed, None)
        n = 0
        start = time.perf_counter()
        while time.perf_counter() - start < 3:
            result = teebi._query(db, b"select sum(Value) from @x", b"json")
            if not result:
                raise RuntimeError(teebi._error(db))
            try:
                assert json.loads(c.string_at(result))[0]["rows"] == [[4999950000]]
            finally:
                teebi._free(result)
            n += 1
        total = time.perf_counter() - start
        print(n, "queries; ms/query: source %.3f, remaining %.3f" %
              (1000 * elapsed / n, 1000 * (total - elapsed) / n))
    finally:
        teebi._close(db)
