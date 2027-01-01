"""Exercise the same sources through the library and optional native parser demo."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory
from threading import Thread
from zipfile import ZipFile, ZIP_DEFLATED
import sys

from check import open_db, close, run


def exercise(db, root):
    folder = root / "monthly sales"
    (folder / "old").mkdir(parents=True)
    for name, body in {
        "b.csv": "Amount,City,Code\n2.5,Rome,IT\n",
        "a.csv": "City,Amount\nParis,1\n",
        "old/c.csv": "City,Amount\nOslo,3\n",
        "skip.sql": "invalid SQL",
    }.items():
        (folder / name).write_text(body, encoding="utf-8")
    archive = root / "sales.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as z:
        for path in folder.rglob("*"):
            if path.is_file():
                z.write(path, path.relative_to(folder))

    def rows(path, fields="*"):
        quoted = str(path).replace("'", "''")
        return run(db, f"select {fields} from '{quoted}'")[0]["rows"]

    for ext, body in {
        "ini": "; sample\n[one]\nname=Monitor\nprice=250\n[two]\nname=Keyboard\nprice=45.5\n",
        "yaml": "products:\n  - name: Monitor\n    price: 250\n  - name: Keyboard\n    price: 45.5\n",
        "yml": "- name: 'Monitor'\n  price: 250 # comment\n- name: Keyboard\n  price: 45.5\n",
        "toml": '[[products]]\nname="Monitor"\nprice=250\n[[products]]\nname="Keyboard"\nprice=45.5\n',
    }.items():
        path = root / ("products." + ext)
        path.write_text(body, encoding="utf-8")
        assert rows(path, "name,price") == [["Monitor", 250], ["Keyboard", 45.5]], ext
        assert rows(path, "sum(price)") == [[295.5]]
    path = root / "codes.yml"
    path.write_text('- code: "001"\n  note: "A # B"\n- code: "002"\n', encoding="utf-8")
    assert rows(path) == [["001", "A # B"], ["002", None]]
    for ext, body in [("ini", "a=1\na=2"), ("yaml", "x: *alias"), ("toml", "[broken")]:
        path = root / ("bad." + ext)
        path.write_text(body, encoding="utf-8")
        try:
            rows(path)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid input accepted: " + ext)

    expected = [["Paris", 1, None], ["Rome", 2.5, "IT"]]
    for source in (folder, archive):
        assert rows(source) == expected
        assert rows(source / "?.csv") == expected
        assert rows(source / "**/*.csv", "sum(Amount)") == [[6.5]]
        assert rows(source / "old/c.csv") == [["Oslo", 3]]
        assert rows(source / "**/*.csv", "_filename,_extension,_row_number") == [
            ["a.csv", "csv", 1], ["b.csv", "csv", 1], ["c.csv", "csv", 1]]
        assert rows(source / "**/*.csv", "Code") == [[None], ["IT"], [None]]
        if len(sys.argv) > 1:
            output = check_output([sys.argv[1], str(source / "**/*.csv")], text=True)
            assert [r.split("\t")[0] for r in output.splitlines()] == ["Paris", "Rome", "Oslo"]

    (root / "bad.csv").write_text("City,Amount\nParis,invalid\n")
    (root / "good.csv").write_text("City,Amount\nOslo,2\n")
    with ZipFile(root / "bad.zip", "w") as z:
        z.writestr("../outside.csv", "City\nOslo\n")
    for path in (folder / "missing*.csv", root / "*.csv", root / "bad.zip",
                 archive / "../good.csv", folder / "skip.sql"):
        try:
            rows(path)
        except ValueError:
            continue
        raise AssertionError(path)

    grouped = run(db, f"select _filename,sum(Amount) from '{archive.as_posix()}/**/*.csv' "
                      "group by _filename order by _filename")
    assert grouped[0]["rows"] == [["a.csv", 1], ["b.csv", 2.5], ["c.csv", 3]]

    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}"
            assert rows(url + "/good.csv?v=2") == [["Oslo", 2]]
            assert rows(url + "/sales.zip/*.csv") == expected
            if len(sys.argv) > 1:
                for resource in ("/good.csv?v=2", "/sales.zip/old/c.csv"):
                    output = check_output([sys.argv[1], url + resource], text=True)
                    assert output.startswith("Oslo\t"), output
            assert rows(url + "/sales.zip/old/c.csv", "_url,_filename") == [
                [url + "/sales.zip", "c.csv"]]
            try:
                rows(url + "/missing.csv")
            except ValueError:
                pass
            else:
                raise AssertionError("HTTP 404 accepted as a table")
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    db = open_db()
    try:
        with TemporaryDirectory() as tmp:
            exercise(db, Path(tmp))
    finally:
        close(db)
    print("Source checks passed")
