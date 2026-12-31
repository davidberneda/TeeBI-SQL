"""Build preview packages from verified GitHub release archives."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

src = Path(__file__).resolve().parent
repo = src.parent
config = json.loads((repo / "publish/release.json").read_text())
version = config["version"]
preview = config["preview"]
py_version = version + (f"rc{preview}" if preview else "")
package_version = version + (f"-preview.{preview}" if preview else "")
archives = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else repo / f"build/artifacts/v{version}"
out = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else repo / "build/packages"
out.mkdir(parents=True, exist_ok=True)
checks = {name: digest for digest, name in
          (line.split() for line in (src / "SHA256SUMS.txt").read_text().splitlines())}
url = "https://github.com/davidberneda/TeeBI-SQL"
summary = "Embedded SQL for CSV, Excel, JSON and XML files"
intro = f"""# TeeBI-SQL

{summary}. The native engine runs in your application, without a database server.
Windows x64 and Linux x64 (glibc 2.34+, zlib and libgcc_s) only.
Run trusted SQL only. Each call opens a separate in-memory session.
Use one thread at a time. Relative paths start in the working directory.

[Documentation and examples]({url})

"""
sql = "CREATE TABLE t (n INTEGER); INSERT INTO t VALUES (10),(21); SELECT SUM(n) AS total FROM t"
examples = {
    "node": f"""\x60\x60\x60js
const {{ query }} = require('teebi-sql');
console.log(query("{sql}")[0].rows);
console.log(query("{sql}", "csv"));
\x60\x60\x60
JavaScript numbers can lose precision for large integers.""",
    "dotnet": f"""\x60\x60\x60csharp
Console.WriteLine(TeeBI.Sql.Query("{sql}"));
Console.WriteLine(TeeBI.Sql.Query("{sql}", "csv"));
\x60\x60\x60
The .NET 8 API returns a UTF-8 result decoded as a string.""",
    "python": f"""\x60\x60\x60python
import teebi
print(teebi.query("{sql}")[0]["rows"])
print(teebi.query("{sql}", "csv"))
\x60\x60\x60"""
}


def run(args, cwd):
    subprocess.run(args, cwd=cwd, check=True)


def wheel(root, tag, file, binary, notice):
    folder = root / tag
    package = folder / "teebi"
    info = folder / f"teebi_sql-{py_version}.dist-info"
    package.mkdir(parents=True)
    info.mkdir()
    shutil.copy(src / "python/__init__.py", package)
    (package / file).write_bytes(binary)
    (info / "LICENSE").write_bytes(notice)
    (info / "WHEEL").write_text(
        f"Wheel-Version: 1.0\nGenerator: TeeBI-SQL\nRoot-Is-Purelib: false\nTag: py3-none-{tag}\n",
        encoding="utf-8")
    (info / "METADATA").write_text(
        f"Metadata-Version: 2.3\nName: teebi-sql\nVersion: {py_version}\nSummary: {summary}\n"
        f"Project-URL: Source, {url}\nLicense: MIT\nRequires-Python: >=3.9\n"
        "Description-Content-Type: text/markdown\n\n" + intro + examples["python"] + "\n",
        encoding="utf-8")
    run([sys.executable, "-m", "wheel", "pack", str(folder), "-d", str(out)], root)


with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    for name in ("node", "dotnet"):
        shutil.copytree(src / name, root / name, ignore=shutil.ignore_patterns("bin", "obj", "node_modules"))
        (root / name / "README.md").write_text(intro + examples[name] + "\n", encoding="utf-8")
    manifest = root / "node/package.json"
    metadata = json.loads(manifest.read_text())
    metadata["version"] = package_version
    manifest.write_text(json.dumps(metadata, indent=2) + "\n")
    for os_name, rid, tag, file in [
        ("windows", "win-x64", "win_amd64", "TeeBISQL.dll"),
        ("linux", "linux-x64", "manylinux_2_34_x86_64", "libTeeBISQL.so")
    ]:
        archive = archives / f"TeeBI-SQL-{version}-{os_name}-x64.zip"
        if hashlib.sha256(archive.read_bytes()).hexdigest() != checks[archive.name]:
            raise ValueError(f"Checksum mismatch: {archive}")
        with zipfile.ZipFile(archive) as z:
            binary = z.read(file)
            for name in ("node", "dotnet"):
                for license_file in ("LICENSE", "LICENSE-TeeBI.txt"):
                    (root / name / license_file).write_bytes(z.read(license_file))
            notice = z.read("LICENSE") + b"\n" + z.read("LICENSE-TeeBI.txt")
        (root / "node" / file).write_bytes(binary)
        native = root / "dotnet/runtimes" / rid / "native"
        native.mkdir(parents=True)
        (native / file).write_bytes(binary)
        wheel(root, tag, file, binary, notice)
    run([shutil.which("npm.cmd") or "npm", "pack", "--pack-destination", str(out)], root / "node")
    run(["dotnet", "pack", "-c", "Release", "-o", str(out), "-p:NuGetAudit=false", f"-p:PackageVersion={package_version}"], root / "dotnet")
