import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from windows_comparison import BUILD, HERE, OUT, ROOT, TARGETS, library, syntax


def paired(target, cpu, remaining=False, tags=('old05', 'current06'), rounds=10):
    import ctypes
    import time
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    mask = kernel.SetThreadAffinityMask
    mask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
    mask.restype = ctypes.c_size_t
    if not mask(kernel.GetCurrentThread(), 1 << cpu):
        raise ctypes.WinError(ctypes.get_last_error())
    primary = ("group20", "filter", "join_sum", "group1000", "min_max", "join_where")
    if remaining:
        for i in range(-1, 10):
            times = [[], []]
            for j in (i % 2, 1 - i % 2):
                _, query, close = syntax.connect("TeeBI-SQL", library(tags[j] + "/" + target), times[j])
                try:
                    if query(syntax.CASES["count"]) != [[1000000]]:
                        raise ValueError("CSV count")
                finally:
                    close()
            if i >= 0:
                print(target, cpu, "import_both", i, times[0][0], times[1][0], flush=True)
    engines = [syntax.connect("TeeBI-SQL", library(tag + "/" + target))
               for tag in tags]
    try:
        for case in syntax.CASES:
            if remaining is not None and (case in primary) == remaining:
                continue
            sql = syntax.CASES[case]
            expected = engines[0][1](sql)
            if engines[1][1](sql) != expected:
                raise ValueError(case)
            for i in range(rounds):
                elapsed = [0, 0]
                for j in (i % 2, 1 - i % 2):
                    start = time.perf_counter_ns()
                    rows = engines[j][1](sql)
                    elapsed[j] = (time.perf_counter_ns() - start) / 1e6
                    if rows != expected:
                        raise ValueError(case)
                print(target, cpu, case, i, *elapsed, flush=True)
    finally:
        for _, _, close in engines:
            close()


def remaining():
    cpu = (OUT / "paired.txt").read_text().split()[1]
    with (OUT / "remaining.txt").open("w") as stream:
        for target in ("d64", "d32", "f64", "f32"):
            exe = BUILD / "bench32/python.exe" if target.endswith("32") else sys.executable
            subprocess.run([exe, __file__, "paired", target, cpu, "rest"], stdout=stream, check=True)
            print("Remaining", target, flush=True)


def extra():
    import psutil
    samples = [psutil.cpu_percent(1, percpu=True) for _ in range(5)]
    # Select a lightly loaded logical CPU once, before timing either version.
    allowed = psutil.Process().cpu_affinity()
    cpu = min((i for i in allowed if i < 32), key=lambda i: sum(s[i] for s in samples))
    print("Logical CPU", cpu, [s[cpu] for s in samples], flush=True)
    with (OUT / "paired.txt").open("w") as stream:
        for target in ("d64", "d32", "f64", "f32"):
            exe = BUILD / "bench32/python.exe" if target.endswith("32") else sys.executable
            subprocess.run([exe, __file__, "paired", target, str(cpu)], stdout=stream, check=True)
            print("Paired", target, flush=True)
    with (OUT / "restaurants.txt").open("w") as stream:
        for name in TARGETS[2:]:
            exe = BUILD / "bench32/python.exe" if name.endswith("32") else sys.executable
            print(name, file=stream, flush=True)
            subprocess.run([exe, __file__, "restaurants", name], stdout=stream, check=True)
            print("Restaurants", name, flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["compare"]:
        # compare TARGET CPU BASELINE CANDIDATE ROUNDS
        paired(sys.argv[2], int(sys.argv[3]), None, tuple(sys.argv[4:6]), int(sys.argv[6]))
    elif sys.argv[1:2] == ["extra"]:
        extra()
    elif sys.argv[1:2] == ["paired"]:
        paired(sys.argv[2], int(sys.argv[3]), len(sys.argv) == 5)
    elif sys.argv[1:2] == ["remaining"]:
        remaining()
    elif sys.argv[1:2] == ["restaurants"]:
        import runpy
        sys.path.insert(0, str(OUT / sys.argv[2] / "tests"))
        import check
        sys.argv[1:] = [str(ROOT.parent / "BI/sampledata")]
        runpy.run_path(str(HERE / "restaurants.py"), run_name="__main__")
