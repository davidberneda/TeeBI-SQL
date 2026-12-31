"""Linux: python3 benchmarks/compilers.py [CPU number]."""
import hashlib
import json
import os
import resource
import statistics
import subprocess
import sys
import time
from run import ROOT, generate
from syntax import CASES, connect

LIBS = {"Delphi": "linux64", "FPC": "linux64-fpc"}


def worker(name):
    lib = ROOT / "build" / LIBS[name] / "libTeeBISQL.so"
    times = {"import": []}
    digest, query, close = connect("TeeBI-SQL", lib, times["import"])
    results = {}
    try:
        for case, sql in CASES.items():
            rows = query(sql)
            results[case] = hashlib.sha256(json.dumps(rows).encode()).hexdigest()
            times[case] = []
            for _ in range(5):
                start = time.perf_counter_ns()
                actual = query(sql)
                times[case].append((time.perf_counter_ns() - start) / 1e6)
                if actual != rows:
                    raise ValueError(f"Unstable output for {case}")
    finally:
        close()
    return dict(name=name, sha256=digest, times=times, results=results,
                rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)


def main(cpu):
    os.sched_setaffinity(0, {cpu})
    generate()
    runs = []
    for name in list(LIBS) + list(reversed(LIBS)):
        run = json.loads(subprocess.check_output([sys.executable, __file__, "--worker", name]))
        if runs and run["results"] != runs[0]["results"]:
            raise ValueError([k for k, v in run["results"].items() if runs[0]["results"][k] != v])
        runs.append(run)
    (ROOT / "build" / "compilers.json").write_text(json.dumps(dict(cpu=cpu, runs=runs), indent=2))
    print("case Delphi_ms FPC_ms FPC/Delphi")
    for key in runs[0]["times"]:
        a, b = [statistics.median(t for r in runs if r["name"] == name for t in r["times"][key])
                for name in LIBS]
        print(f"{key} {a:.4f} {b:.4f} {b/a:.3f}")
    for r in runs:
        print(r["name"], "peak MiB", r["rss"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        print(json.dumps(worker(sys.argv[2])))
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else min(os.sched_getaffinity(0)))
