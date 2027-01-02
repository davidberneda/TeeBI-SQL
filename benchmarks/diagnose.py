"""Run from the root with Win64 Python and duckdb, after compiling with dcc64.

New-Item -ItemType Directory -Force build/profile
dcc64 -Q -B -GD -DRELEASE '-$O+' '-$C-' '-$D-' '-$L-' '-$R-' '-$Q-' '-NSSystem;Winapi;System.Win;Data;Xml;Data.Win;Web;Soap;Datasnap' '-U../BI/sources' '-N0build/profile' '-Ebuild/profile' TeeBISQL.dpr
python benchmarks/diagnose.py 3
python benchmarks/diagnose.py 6 --groups

Argument is seconds per timing window. Sampling runs separately for at least
four seconds per query. Uses existing run.py orders.csv and zones.csv.
"""
import json
import ctypes as c, time, threading, re, bisect, collections, statistics, sys
from pathlib import Path
import duckdb
from run import GROUP, FILTER, JOIN, DATA, ZONES
dll = DATA.parent / 'profile/TeeBISQL.dll'
lib = c.CDLL(str(dll))
p = c.c_void_p



def bind(name, r, *args):
    f = getattr(lib, 'teebi_' + name)
    f.restype, f.argtypes = (r, args)
    return f
db = bind('open', p)()
load = bind('import', c.c_int, p, c.c_char_p, c.c_char_p)
query = bind('query', p, p, c.c_char_p)
free = bind('free', None, p)



def tee(sql):
    a = query(db, sql.encode())
    if not a:
        raise ValueError(bind('error', c.c_char_p, p)(db))
    try:
        return json.loads(c.string_at(a))[0]['rows']
    finally:
        free(a)
d = duckdb.connect()
for name, path in [('orders', DATA), ('zones', ZONES)]:
    if load(db, name.encode(), str(path).encode()):
        raise ValueError(name)
    d.execute(f"create table {name} as from read_csv_auto('{path.as_posix()}')")



def duck(sql):
    return [list(x) for x in d.execute(sql).fetchall()]
threads = d.execute("select current_setting('threads')").fetchone()[0]
print(duckdb.__version__, threads)
cases = [FILTER, GROUP, JOIN, 'SELECT SUM(amount) FROM orders', 'SELECT SUM(amount*2) FROM orders WHERE amount >= 500', 'SELECT amount, COUNT(*) FROM orders GROUP BY amount ORDER BY amount']
clock = time.perf_counter
seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 3
groups_only = "--groups" in sys.argv
if groups_only:
    cases = [GROUP, cases[-1]]
for sql in cases:
    print(sql)
    expected = duck(sql)
    if groups_only:
        if tee(sql) != expected:
            raise ValueError(sql)
        continue
    for fn, n in [(tee, None), (duck, 1), (duck, threads)]:
        if n:
            d.execute(f'set threads={n}')
        if fn(sql) != expected:
            raise ValueError((sql, fn(sql)[:2], expected[:2]))
        times = []
        end = clock() + seconds
        while clock() < end or len(times) < 5:
            t = clock()
            rows = fn(sql)
            times.append((clock() - t) * 1000)
            if rows != expected:
                raise ValueError(sql)
        print(fn.__name__, n, len(times), round(statistics.median(times), 3))

# Attribute instruction pointers to the nearest preceding public symbol.
mapping = dll.with_suffix('.map').read_text(errors='replace')
code_size = int(re.search('0001:[0-9A-F]+ +([0-9A-F]+)H +[.]text', mapping)[1], 16)
symbols = mapping.split('Publics by Value')[1]
pairs = sorted(((int(x, 16), y) for x, y in re.findall('^ 0001:([0-9A-F]+) +([^\\s]+)', symbols, re.M)))
addresses, names = zip(*pairs)
if sys.platform != 'win32' or c.sizeof(p) != 8:
    raise RuntimeError('Win64 required')
# Keep the GIL while sampling the main thread inside the native query.
k = c.PyDLL('kernel32.dll')
k.OpenThread.restype = p
handle = p(k.OpenThread(10, False, threading.get_native_id()))
if not handle:
    raise OSError()

# Windows AMD64 CONTEXT requires 16-byte alignment. Read only control registers.
buf = c.create_string_buffer(1250)
ctx = c.addressof(buf) + 15 & ~15
flags = c.c_uint.from_address(ctx + 48)
rip = c.c_uint64.from_address(ctx + 248)



def sample():
    while not done.wait(0.002):
        flags.value = 1048577
        if k.SuspendThread(handle) == -1:
            raise OSError()
        try:
            ok = k.GetThreadContext(handle, p(ctx))
        finally:
            k.ResumeThread(handle)
        if not ok:
            raise OSError()
        off = rip.value - lib._handle - 4096
        counts[names[bisect.bisect_right(addresses, off) - 1] if 0 <= off < code_size else 'outside'] += 1
# Request finer timer resolution for sampling only, after timings are complete.
timer = c.windll.winmm
fine_timer = timer.timeBeginPeriod(1) == 0
for sql in cases:
    print(sql)
    counts = collections.Counter()
    done = threading.Event()
    worker = threading.Thread(target=sample)
    worker.start()
    try:
        end = clock() + max(4, seconds)
        while clock() < end:
            tee(sql)
    finally:
        done.set()
        worker.join()
    print(sum(counts.values()), counts.most_common(9))
if fine_timer:
    timer.timeEndPeriod(1)
k.CloseHandle(handle)
bind('close', None, p)(db)
d.close()
