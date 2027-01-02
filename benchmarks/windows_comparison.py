"""Run run.measure and syntax.trial in isolated Windows processes of each bitness."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run
import syntax

ROOT = HERE.parent
BUILD = ROOT / "build"
OUT = BUILD / "windows-comparison"
TARGETS = ["SQLite", "DuckDB"] + [
    f"{tag}/{target}" for target in ("d64", "d32", "f64", "f32")
    for tag in ("old05", "current06")
]


def library(name):
    return BUILD / "measure" / name / "TeeBISQL.dll"


def worker(suite, name):
    engine = "TeeBI-SQL" if "/" in name else name
    if suite == "syntax":
        return syntax.trial(engine, library(name))
    if engine == "TeeBI-SQL":
        # Give the original check.py its expected relative DLL layout.
        run.ROOT = OUT / name
    result = run.measure(engine)
    if engine == "TeeBI-SQL":
        result["version"] = name.split("/")[0]
    return result


def main():
    totals, filtered, joined = run.generate()
    hashes = {}
    for name in TARGETS[2:]:
        root = OUT / name
        folder = root / "build" / ("Win" + name[-2:])
        folder.mkdir(parents=True, exist_ok=True)
        (root / "tests").mkdir(exist_ok=True)
        shutil.copyfile(ROOT / "tests/check.py", root / "tests/check.py")
        shutil.copyfile(library(name), folder / "TeeBISQL.dll")
        hashes[name] = hashlib.sha256(library(name).read_bytes()).hexdigest()
    reference = {}
    for suite in ("original", "syntax"):
        path = OUT / (suite + ".jsonl")
        with path.open("w") as stream:
            for i in range(3):
                for name in TARGETS[i:] + TARGETS[:i]:
                    exe = BUILD / "bench32/python.exe" if name.endswith("32") else sys.executable
                    r = json.loads(subprocess.check_output([exe, __file__, suite, name]))
                    if suite == "original":
                        if (dict(r.pop("group_rows")) != totals or dict(r.pop("join_rows")) != joined
                                or r.pop("filter_rows") != [[filtered]]):
                            raise ValueError(name)
                    else:
                        for case, (rows, ms) in r["results"].items():
                            if rows is None:
                                raise ValueError((name, case, ms))
                            if rows != reference.setdefault(case, rows):
                                raise ValueError((name, case, "SQLite mismatch"))
                            r["results"][case] = ms
                    record = dict(target=name, trial=i, sha256=hashes.get(name), data=r)
                    print(json.dumps(record), file=stream, flush=True)
                    print(suite, i, name, flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        print(json.dumps(worker(*sys.argv[1:])))
    else:
        main()
