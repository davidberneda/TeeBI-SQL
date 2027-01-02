"""Compare the BI SQL fixtures via the public API of each supplied library."""
import ctypes as c
import json
from pathlib import Path
import re
import sqlite3
import sys


def execute(lib, sql):
    db = lib.teebi_open()
    if not db:
        raise RuntimeError("Cannot open database")
    try:
        p = lib.teebi_query(db, sql.encode())
        if not p:
            return ("error", lib.teebi_error(db).decode(errors="replace"))
        try:
            return ("ok", [r["rows"] for r in json.loads(c.string_at(p))])
        finally:
            lib.teebi_free(p)
    finally:
        lib.teebi_close(db)


def reference(sql):
    db = sqlite3.connect(":memory:")
    try:
        results = []
        start = 0
        for i, char in enumerate(sql):
            if char == ";" and sqlite3.complete_statement(sql[start:i+1]):
                cursor = db.execute(sql[start:i+1])
                if cursor.description:
                    results.append([list(r) for r in cursor])
                start = i+1
        if sql[start:].strip():
            cursor = db.execute(sql[start:])
            if cursor.description:
                results.append([list(r) for r in cursor])
        return ("ok", results)
    finally:
        db.close()


def run(path, cases):
    lib = c.CDLL(str(Path(path).resolve()))
    ptr = c.c_void_p
    for name, result, args in [
        ("open", ptr, []), ("close", None, [ptr]), ("free", None, [ptr]),
        ("query", ptr, [ptr, c.c_char_p]), ("error", c.c_char_p, [ptr])
    ]:
        fn = getattr(lib, "teebi_" + name)
        fn.restype, fn.argtypes = result, args
    return {name: execute(lib, sql) for name, sql in cases.items()}


if __name__ == "__main__":
    fixture, baseline, *targets = sys.argv[1:]
    source = Path(fixture).read_text(encoding="utf-8")
    setup, *parts = re.split(r"^-- case ([\w.-]+)(?:[ \t]+[\w.-]+)?[ \t]*$", source, flags=re.M)
    cases = {k: setup + q for k, q in zip(parts[::2], parts[1::2])}
    assert targets and cases and len(cases)*2 == len(parts)
    expected = {k: reference(q) for k, q in cases.items()}
    old = run(baseline, cases)
    failed = False
    for path in [baseline, *targets]:
        results = old if path == baseline else run(path, cases)
        different = [k for k in cases if results[k] != expected[k]]
        changed = [k for k in cases if results[k] != old[k]]
        print(path, len(cases), "cases", len(different), "SQLite differences", len(changed), "changes")
        for k in sorted(set(changed + different))[:15]:
            print(k, str(expected[k])[:90], str(old[k])[:90], str(results[k])[:90])
        failed |= bool(different)
    sys.exit(int(failed))
