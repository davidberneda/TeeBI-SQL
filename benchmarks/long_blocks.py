"""Time complete SQL requests in alternating blocks of at least three seconds."""
import argparse
import csv
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import syntax

CASES = dict(syntax.CASES, count_column="SELECT COUNT(region) FROM orders",
             count_both="SELECT COUNT(*), COUNT(amount) FROM orders",
             count_filter="SELECT COUNT(*) FROM orders WHERE amount>=500",
             grouped_count="SELECT region,COUNT(*) FROM orders GROUP BY region ORDER BY region",
             text_filter="SELECT COUNT(*) FROM orders WHERE region='R07'")


def measure(names, libraries, cases, seconds, rounds, cpu):
    if sys.platform == "win32":
        import ctypes as c
        kernel = c.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = c.c_void_p
        kernel.SetProcessAffinityMask.argtypes = [c.c_void_p, c.c_size_t]
        if cpu >= c.sizeof(c.c_size_t) * 8 or not kernel.SetProcessAffinityMask(
                kernel.GetCurrentProcess(), 1 << cpu):
            raise RuntimeError(f"Cannot select CPU {cpu}")
    else:
        os.sched_setaffinity(0, {cpu})
    sessions = []
    try:
        for lib in libraries:
            sessions.append(syntax.connect("TeeBI-SQL", lib))
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(["case", "round", "build", "calls", "seconds", "ms_per_query"])
        for case in cases:
            sql = CASES[case]
            expected = sessions[0][1](sql)
            for name, (_, query, _) in zip(names, sessions):
                if query(sql) != expected:
                    raise ValueError((case, name))
            order = range(len(names))
            for r in range(rounds):
                for i in (reversed(order) if r % 2 else order):
                    query = sessions[i][1]
                    calls = 0
                    start = time.perf_counter_ns()
                    while True:
                        if query(sql) != expected:
                            raise ValueError((case, names[i]))
                        calls += 1
                        elapsed = time.perf_counter_ns() - start
                        if elapsed >= seconds * 1_000_000_000:
                            break
                    writer.writerow([case, r + 1, names[i], calls, elapsed / 1e9, elapsed / 1e6 / calls])
                    sys.stdout.flush()
    finally:
        for _, _, close in sessions:
            close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=3)
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--cpu", type=int, default=4)
    parser.add_argument("--cases", required=True, nargs="+", choices=CASES)
    parser.add_argument("--libs", required=True, nargs="+", metavar="NAME=PATH")
    args = parser.parse_args()
    if args.seconds < 3 or args.rounds < 2:
        parser.error("Use at least three seconds and two rounds")
    names, paths = zip(*(entry.split("=", 1) for entry in args.libs))
    if len(set(names)) != len(names):
        parser.error("Use a unique name for each build")
    if not syntax.DATA.exists() and not syntax.ZONES.exists():
        syntax.generate()
    measure(names, list(map(Path, paths)), args.cases, args.seconds, args.rounds, args.cpu)
