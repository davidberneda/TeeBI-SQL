"""Linux x86-64. Run from the checkout with old and current library paths."""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

import run
import syntax

OUT = run.ROOT / "build" / "linux-comparison"
NAMES = ["SQLite", "DuckDB", "old-delphi", "new-delphi", "old-fpc", "new-fpc"]


def trial(name, mode, path):
    engine = name if name in NAMES[:2] else "TeeBI-SQL"
    if mode == "syntax":
        return syntax.trial(engine, path)
    if engine == "TeeBI-SQL":
        run.ROOT = OUT / name
    data = run.measure(engine)
    if engine == "TeeBI-SQL":
        data["version"] = name
    return data


def paired(paths, cpu):
    os.sched_setaffinity(0, {cpu})
    for compiler in ("delphi", "fpc"):
        sessions = [syntax.connect("TeeBI-SQL", paths[v + compiler]) for v in ("old-", "new-")]
        try:
            for case, sql in syntax.CASES.items():
                reference = sessions[0][1](sql)
                if sessions[1][1](sql) != reference:
                    raise ValueError(case)
                for i in range(10):
                    pair = [0, 0]
                    for j in (i % 2, 1 - i % 2):
                        start = time.perf_counter_ns()
                        rows = sessions[j][1](sql)
                        pair[j] = (time.perf_counter_ns() - start) / 1e6
                        if rows != reference:
                            raise ValueError(case)
                    yield [compiler, case, i, *pair]
        finally:
            for _, _, close in sessions:
                close()


def main(cpu, libraries):
    paths = dict(zip(NAMES[2:], map(Path, libraries), strict=True))
    OUT.mkdir(exist_ok=True, parents=True)
    metadata = dict(os=platform.platform(), python=platform.python_version(), cpu=cpu,
                    cpus=sorted(os.sched_getaffinity(0)), load=os.getloadavg(), sha256={})
    for name, path in paths.items():
        metadata["sha256"][name] = hashlib.sha256(path.read_bytes()).hexdigest()
        root = OUT / name
        lib = root / "build/linux64/libTeeBISQL.so"
        lib.parent.mkdir(exist_ok=True, parents=True)
        (root / "tests").mkdir(exist_ok=True)
        (root / "tests/check.py").write_bytes((run.ROOT / "tests/check.py").read_bytes())
        if lib.is_symlink():
            lib.unlink()
        lib.symlink_to(path.resolve())
    totals, filtered, joined = run.generate()
    reference = {}
    for mode in ("original", "syntax"):
        with (OUT / (mode + ".jsonl")).open("w") as stream:
            for i in range(3):
                for name in NAMES[i:] + NAMES[:i]:
                    data = json.loads(subprocess.check_output(
                        [sys.executable, __file__, "--trial", name, mode, paths.get(name, "-")]))
                    if mode == "original":
                        if (dict(data.pop("group_rows")) != totals or dict(data.pop("join_rows")) != joined
                                or data.pop("filter_rows") != [[filtered]]):
                            raise ValueError(name)
                    else:
                        for k, (rows, ms) in data["results"].items():
                            if rows is None or rows != reference.setdefault(k, rows):
                                raise ValueError((name, k, ms))
                            data["results"][k] = ms
                    print(json.dumps(dict(target=name, trial=i, data=data)), file=stream, flush=True)
                    print(mode, i, name, flush=True)
    with (OUT / "paired.jsonl").open("w") as stream:
        for record in paired(paths, cpu):
            print(json.dumps(record), file=stream, flush=True)
            if record[2] == 9:
                print(*record[:2], flush=True)
    metadata["end_load"] = os.getloadavg()
    (OUT / "metadata.json").write_text(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    if sys.argv[1] == "--trial":
        print(json.dumps(trial(*sys.argv[2:])))
    else:
        main(int(sys.argv[1]), sys.argv[2:])
