"""Install the generated packages in a disposable project and check all three APIs."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from prepare import out, package

folder = out / "bindings"
tag = "win_amd64" if os.name == "nt" else "manylinux_2_34_x86_64"
wheel, = folder.glob(f"*-{tag}.whl")
npm = shutil.which("npm.cmd") or "npm"
sql = "SELECT SUM(Amount) AS total FROM 'sales.csv'"

with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    (root / "sales.csv").write_text("Country,Amount\nUK,10\nUK,20\nUS,1\n")

    def run(*cmd):
        subprocess.run(cmd, check=True, cwd=root)

    run(sys.executable, "-m", "pip", "install", "--no-index", "--target", work, str(wheel))
    run(sys.executable, "-c", f"import teebi; assert teebi.query({sql!r})[0]['rows']==[[31]]")
    (root / "package.json").write_text('{"private":true}')
    run(npm, "install", "--no-fund", "--no-audit", str(folder / f"teebi-sql-{package}.tgz"))
    run("node", "-e", "require('node:assert/strict').deepEqual(require('teebi-sql').query("
        + json.dumps(sql) + ")[0].rows, [[31]])")
    run("dotnet", "new", "console", "--framework", "net8.0", "--no-restore")
    run("dotnet", "add", "package", "TeeBI.Sql", "--version", package, "--source", str(folder),
        "--no-restore")
    (root / "Program.cs").write_text(
        'using System.Text.Json;\nvar text = TeeBI.Sql.Query(' + json.dumps(sql) + ');\n'
        'if (JsonDocument.Parse(text).RootElement[0].GetProperty("rows")[0][0].GetInt32() != 31) '
        'throw new Exception(text);\n')
    run("dotnet", "restore", "--source", str(folder), "--packages", str(root / "cache"),
        "-p:NuGetAudit=false")
    run("dotnet", "run", "--no-restore")
    print("Python, Node.js and .NET returned 31")
