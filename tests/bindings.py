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


assert rows("select Value from @x where Value in (@y)", x=[1, 2], y=[None, 1]) == [[1]]
assert rows("select Value from @x where Value=@n", x=[1, 2], n=None) == []
assert rows("select @n as X from @x where @n is null", x=[1, 2], n=None) == [[None], [None]]
assert rows("select Value from @x where Value>=@d", x=[datetime(2025, 1, 1), datetime(2026, 1, 1)],
            d=datetime(2026, 1, 1)) == [["2026-01-01"]]
assert rows("select Value from @x where Value=@flag", x=[True, False], flag=True) == [[True]]
assert rows("select Value from @x where Value=@large", x=[2**55+1, 2**55], large=2**55+1) == [[2**55+1]]
assert rows("select Value*@rate as r from @x", x=[1, 2], rate=1.5) == [[1.5], [3]]
invalid("select Value from @x where Value in (@unknown)", x=[1, 2])

employees = [{"Name": "Anna", "Salary": 10}, {"Name": "Pau", "Salary": 20}]
params = {"Employees": employees, "Edit1.Text": "Anna", "N": 2, "Names": ["Pau", "Other"]}
assert rows("select * from @Employees where Name = @Edit1.Text", **params) == [["Anna", 10]]
assert rows("select @Edit1.Text as Label from @Employees", **params) == [["Anna"], ["Anna"]]
assert rows("select Name from @Employees where Salary*@N > 30", **params) == [["Pau"]]
assert rows("select Name from @Employees where Name like @pattern", pattern="An%", **params) == [["Anna"]]
assert rows("select Name from @Employees where Salary between @N and @max", max=15, **params) == [["Anna"]]
assert rows("select Name from @Employees where Name in (@Names, @Edit1.Text)", **params) == [["Anna"], ["Pau"]]
assert rows("select * from @Employees where Name not in (@xs)", xs=[None, "Anna"], **params) == []
assert rows("select Name from @Employees where Name not in (@xs)", xs=[], **params) == [["Anna"], ["Pau"]]
assert rows("select Name from @Employees where Name in (@xs)", xs=[], **params) == []
assert rows("select sum(Salary*@N) as Total from @Employees", **params) == [[60]]
assert rows("select sum(@N) as Total from @Employees", **params) == [[4]]
assert rows("select sum(Salary)*@N as Total from @Employees having sum(Salary)>@N", **params) == [[60]]
assert rows("select Salary*@N as K, count(*) as C from @Employees group by K order by K", **params) == [[20, 1], [40, 1]]
assert rows("select Name from @Employees order by Salary*@N desc", **params) == [["Pau"], ["Anna"]]
assert rows("select a.Name from @Employees a join @Employees b on a.Name=b.Name "
            "where a.Name=@Edit1.Text", **params) == [["Anna"]]
assert rows("select case when Salary>@N then @Edit1.Text else Name end as Label from @Employees",
            **params) == [["Anna"], ["Anna"]]
assert rows("select Name from @Employees where Salary > (select min(Salary) from @Employees "
            "where Salary > @N)", **params) == [["Pau"]]
assert rows("select Value from @x where Value='@Parametre'", x=["@Parametre"], Parametre="other") == [["@Parametre"]]
assert rows("select Name from @Employees where Name=@input", input="x' OR 1=1 --", **params) == []
assert rows("create table t (v integer); insert into t values(@N); update t set v=v*@N "
            "where v=@N; delete from t where v<@N; select * from t", **params) == [[4]]
invalid("select Name from @Employees where Name=@Missing", **params)
invalid("select Name from @Employees where Name=@Names", **params)
invalid("select Name from @Employees where Name in (@Employees)", **params)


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
data.calls = 0
assert rows("select Value from @x where Value in (@x) and Value in (@x)", x=data) == [[1], [2]]
assert data.calls == once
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
