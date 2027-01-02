"""List static call sites from the FPC -al assembler emitted by BuildIndexes.ps1 -Assembly."""
import re
import sys
from pathlib import Path


def scan(directory):
    files = sorted(Path(directory).glob("*.s"))
    if not files:
        raise SystemExit(f"No assembler listings in {directory}. Build with -Assembly.")
    for path in files:
        label = source = ""
        with path.open(errors="replace") as stream:
            for number, line in enumerate(stream, 1):
                line = line.rstrip()
                if line.startswith("# ["):
                    source = line
                if line.endswith(":") and not line.startswith((".", "\t")):
                    label = line.split("$$_")[-1].split("$")[0].rstrip(":")
                    source = ""
                if re.search(r"\bcall[qwl]?\s+_+fpc_local_unwind\b", line, re.I):
                    yield f"{path.name}:{number} {label} {source}"


if __name__ == "__main__":
    for directory in sys.argv[1:]:
        sites = list(scan(directory))
        print(f"{directory} ({len(sites)} static calls)")
        for site in sites:
            print(site)
