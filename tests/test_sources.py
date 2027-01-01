"""Exercise the same sources through the library and optional native parser demo."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory
from threading import Thread
from zipfile import ZipFile, ZIP_DEFLATED
import gzip
import io
import tarfile
import sys

from check import open_db, close, run


def make_workbook(path):
    """Two worksheets with distinct values, using only the standard library."""
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with ZipFile(path, "w", ZIP_DEFLATED) as book:
        book.writestr("xl/workbook.xml", f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets>'
                      '<sheet name="January" sheetId="1" r:id="r1"/>'
                      '<sheet name="Last Month" sheetId="2" r:id="r2"/></sheets></workbook>')
        book.writestr("xl/_rels/workbook.xml.rels",
                      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                      + ''.join(f'<Relationship Id="r{i}" Type="{rel}/worksheet" Target="worksheets/sheet{i}.xml"/>'
                                for i in (1, 2)) + '</Relationships>')
        for i, value in enumerate((15, 42), 1):
            book.writestr(f"xl/worksheets/sheet{i}.xml", f'<worksheet xmlns="{ns}"><sheetData>'
                          '<row r="1"><c r="A1" t="inlineStr"><is><t>Amount</t></is></c></row>'
                          f'<row r="2"><c r="A2"><v>{value}</v></c></row></sheetData></worksheet>')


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

    book = root / "report.xlsx"
    pdf = root / "sales.pdf"
    pdf.write_bytes((Path(__file__).resolve().parents[1] / "examples/sales.pdf").read_bytes())
    assert rows(pdf, "_filename,Amount") == [["sales.pdf", 10], ["sales.pdf", 21]]
    (root / "empty.pdf").write_bytes(b"%PDF-1.4\n%%EOF\n")
    make_workbook(book)
    assert rows(book / "january", "Amount") == [[15]]
    assert rows(book / "Last Month", "_filename,Amount") == [["report.xlsx", 42]]
    sheet = (book / "January").as_posix().replace("'", "''")
    assert run(db, f"select Amount,count(*) from '{sheet}' group by Amount")[0]["rows"] == [[15, 1]]
    page = root / "report.html"
    table = '<table {}><tr><th>Amount</th></tr><tr><td>{}</td></tr></table>'
    first = table.format('id="sales"', 15)
    page.write_text("<html><body>" + first + table.format("", 42) +
                    table.format('name="Returns"', 3) + "</body></html>")
    assert rows(page / "SALES") == [[15]]
    assert rows(page / "Table2", "Amount") == [[42]]
    assert rows(page / "Returns") == [[3]]
    single = root / "single.htm"
    single.write_text(first)
    assert rows(single / "sales") == rows(single) == [[15]]
    duplicate = root / "duplicate.htm"
    duplicate.write_text("<html>" + first * 2 + "</html>")
    broken = root / "broken.html"
    broken.write_text("<html><table></html>")
    for path in (page, book, page / "Table4", book / "Missing", single / "wrong",
                 duplicate / "sales", broken / "Table1", root / "empty.pdf"):
        try:
            rows(path)
        except ValueError:
            continue
        raise AssertionError(path)

    samples = Path(__file__).resolve().parents[2] / "BI" / "sampledata"
    if samples.exists():
        original = rows(samples / "ChartXYZ.csv")
        assert len(original) == 36
        assert rows(samples / "ChartXYZ.csv.gz") == original
        for suffix in ("tar", "tar.gz"):
            sample = samples / ("ChartXYZ." + suffix)
            assert rows(sample) == original
            assert rows(sample / "nested/ChartXYZ.csv") == original
            assert rows(sample / "**/*.csv") == original * 2
            if len(sys.argv) > 1:
                output = check_output([sys.argv[1], str(sample / "**/*.csv")], text=True)
                assert len(output.splitlines()) == 72

    def make_tar(name, kind=tarfile.REGTYPE):
        data = io.BytesIO()
        with tarfile.open(fileobj=data, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            entry = tarfile.TarInfo(name)
            entry.type = kind
            body = b"City,Amount\nOslo,3\n"
            entry.size = len(body)
            tar.addfile(entry, io.BytesIO(body))
        return data.getvalue()

    raw = make_tar("old/c.csv")
    (root / "sales.tgz").write_bytes(gzip.compress(raw))
    assert rows(root / "sales.tgz/old/?.csv") == [["Oslo", 3]]
    for bad in (raw[:600], b"x" + raw[1:], make_tar("../out.csv"),
                make_tar("link.csv", tarfile.SYMTYPE), make_tar("/absolute.csv")):
        path = root / "bad.tar"
        path.write_bytes(bad)
        try:
            rows(path / "**/*.csv")
        except ValueError:
            continue
        raise AssertionError("Invalid TAR accepted")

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
    packed = root / "good.csv.gz"
    payload = gzip.compress((root / "good.csv").read_bytes())
    packed.write_bytes(payload)
    assert rows(packed) == [["Oslo", 2]]
    assert rows(packed, "_filename,_extension,_archive") == [["good.csv", "csv", packed.as_posix()]]
    if len(sys.argv) > 1:
        assert check_output([sys.argv[1], str(packed)], text=True).startswith("Oslo\t")
    (root / "bad.csv.gz").write_bytes(b"not compressed data")
    (root / "short.csv.gz").write_bytes(payload[:-5])
    (root / "bad.sql.gz").write_bytes(payload)
    with ZipFile(root / "bad.zip", "w") as z:
        z.writestr("../outside.csv", "City\nOslo\n")
    for path in (folder / "missing*.csv", root / "*.csv", root / "bad.zip",
                 archive / "../good.csv", folder / "skip.sql", root / "bad.csv.gz",
                 root / "short.csv.gz", root / "bad.sql.gz"):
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
            assert rows(url + "/sales.pdf", "sum(Amount)") == [[31]]
            assert rows(url + "/report.xlsx/January", "_url,Amount") == [[url + "/report.xlsx", 15]]
            assert rows(url + "/report.html/Table2") == [[42]]
            assert rows(url + "/good.csv?v=2") == [["Oslo", 2]]
            assert rows(url + "/good.csv.gz?v=2", "_filename,_url,Amount") == [
                ["good.csv", url + "/good.csv.gz?v=2", 2]]
            assert rows(url + "/sales.zip/*.csv") == expected
            assert rows(url + "/sales.tgz/**/*.csv", "_filename,Amount") == [["c.csv", 3]]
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
