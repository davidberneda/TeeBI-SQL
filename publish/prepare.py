"""Prepare native packages from the reviewed release archives. No uploads."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
config = json.loads((HERE / "release.json").read_text())
version = config["version"]
preview = config["preview"]
if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) or type(preview) is not int or preview < 0:
    raise ValueError("Invalid release.json")
tag = f"v{version}"
package = version + (f"-preview.{preview}" if preview else "")
url = f"https://github.com/davidberneda/TeeBI-SQL/releases/download/{tag}"
archives = ROOT / "build/artifacts" / tag
out = ROOT / "build/publish" / package
checks = dict((name, sha) for sha, name in
              (line.split() for line in (ROOT / "packages/SHA256SUMS.txt").read_text().splitlines()))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def filename(platform):
    return f"TeeBI-SQL-{version}-{platform}.zip"


def archive(platform):
    path = archives / filename(platform)
    expected = checks[path.name]
    if not path.exists():
        archives.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(f"{url}/{path.name}", timeout=90) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Download failed verification: {path.name}")
        path.write_bytes(data)
    if digest(path) != expected:
        raise ValueError(f"Checksum mismatch: {path}")
    return path


def bindings():
    for platform in ("windows-x64", "linux-x64"):
        archive(platform)
    subprocess.run([sys.executable, HERE.parent / "packages/build.py", archives, out / "bindings"], check=True)


def deb():
    debver = version + (f"~rc{preview}" if preview else "") + "-1"
    folder = out / "apt"
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(archive("linux-x64")) as z:
        root = Path(tmp)
        for file, dest in [("libTeeBISQL.so", "lib/x86_64-linux-gnu"), ("teebi_sql.h", "include")]:
            target = root / "usr" / dest / file
            target.parent.mkdir(parents=True)
            target.write_bytes(z.read(file))
        doc = root / "usr/share/doc/teebi-sql"
        doc.mkdir(parents=True)
        (doc / "copyright").write_bytes(z.read("LICENSE") + b"\n" + z.read("LICENSE-TeeBI.txt"))
        control = root / "DEBIAN"
        control.mkdir()
        (control / "control").write_text(f"""Package: teebi-sql
Version: {debver}
Section: libs
Priority: optional
Architecture: amd64
Maintainer: Steema Software <info@steema.com>
Depends: libc6 (>= 2.34), libgcc-s1, zlib1g
Homepage: https://berneda.com/teebi-sql/
Description: Embedded SQL engine for local files
 Native shared library and C header for querying CSV, Excel, JSON and XML data.
""")
        subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", root,
                        folder / f"teebi-sql_{debver}_amd64.deb"], check=True)


def brew():
    folder = out / "Formula"
    folder.mkdir(parents=True, exist_ok=True)
    def source(platform, indent):
        name = filename(platform)
        return f'{indent}url "{url}/{name}"\n{indent}sha256 "{checks[name]}"'
    for platform in ("macos-arm64", "macos-x64", "linux-x64"):
        archive(platform)
    formula = f'''class TeebiSql < Formula
  desc "Embedded SQL engine for local files"
  homepage "https://berneda.com/teebi-sql/"
  version "{package}"
  license "MIT"

  on_macos do
    on_arm do
{source("macos-arm64", "      ")}
    end
    on_intel do
{source("macos-x64", "      ")}
    end
  end

  on_linux do
    depends_on arch: :x86_64
{source("linux-x64", "    ")}
  end

  def install
    lib.install "libTeeBISQL.#{{OS.mac? ? "dylib" : "so"}}"
    include.install "teebi_sql.h"
    doc.install "LICENSE", "LICENSE-TeeBI.txt"
  end

  test do
    (testpath/"test.c").write <<~EOS
      #include "teebi_sql.h"
      int main(void) {{
        teebi_db *db = teebi_open();
        if (!db) return 1;
        teebi_close(db);
        return 0;
      }}
    EOS
    system ENV.cc, "test.c", "-I#{{include}}", "-L#{{lib}}", "-lTeeBISQL", "-o", "test"
    system "./test"
  end
end
'''
    (folder / "teebi-sql.rb").write_text(formula)


def windows():
    folder = out / "windows"
    folder.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive("windows-x64")) as z:
        for name in ("TeeBISQL.dll", "teebi_sql.h", "LICENSE", "LICENSE-TeeBI.txt"):
            z.extract(name, folder)
    compiler = shutil.which("iscc") or r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
    subprocess.run([compiler, f"/DRelease={package}", f"/DStage={folder}", HERE / "setup.iss"], check=True)
    exe = folder / f"TeeBI-SQL-{package}-setup.exe"
    write_manifests(exe, out)


def write_manifests(exe, destination):
    manifest = destination / "manifests/s/Steema/TeeBI-SQL" / package
    manifest.mkdir(parents=True, exist_ok=True)
    common = f"PackageIdentifier: Steema.TeeBI-SQL\nPackageVersion: {package}\n"
    for suffix, kind, body in [
        ("", "version", "DefaultLocale: en-US\n"),
        (".locale.en-US", "defaultLocale", """PackageLocale: en-US
Publisher: Steema Software
PackageName: TeeBI-SQL
License: MIT
ShortDescription: Embedded SQL library and C header for local files.
PackageUrl: https://berneda.com/teebi-sql/
"""),
        (".installer", "installer", f"""InstallerType: inno
Scope: user
Installers:
- Architecture: x64
  InstallerUrl: {url}/{exe.name}
  InstallerSha256: {digest(exe).upper()}
""")]:
        schema = f"https://aka.ms/winget-manifest.{kind}.1.10.0.schema.json"
        (manifest / f"Steema.TeeBI-SQL{suffix}.yaml").write_text(
            f"# yaml-language-server: $schema={schema}\n\n"
            + common + body + f"ManifestType: {kind}\nManifestVersion: 1.10.0\n")


def local():
    bindings()
    subprocess.run([sys.executable, "-B", HERE / "smoke.py"], check=True)
    brew()
    if sys.platform == "win32":
        windows()
    elif sys.platform == "linux":
        deb()


if __name__ == "__main__":
    commands = {"local": local, "bindings": bindings, "deb": deb, "brew": brew, "windows": windows}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=commands)
    args = parser.parse_args()
    commands[args.target]()
    print(out)
