"""Run from examples with TeeBI-SQL v0.2.0 or later."""
import ctypes as c
import sys
from pathlib import Path

filename = {"win32": "TeeBISQL.dll", "darwin": "libTeeBISQL.dylib"}.get(
    sys.platform, "libTeeBISQL.so")
lib = c.CDLL(str(Path(sys.argv[1] if len(sys.argv) > 1 else filename).resolve()))
ptr, text = c.c_void_p, c.c_char_p
lib.teebi_open.argtypes, lib.teebi_open.restype = [], ptr
lib.teebi_query_format.argtypes, lib.teebi_query_format.restype = [ptr, text, text], ptr
lib.teebi_error.argtypes, lib.teebi_error.restype = [ptr], text
lib.teebi_free.argtypes, lib.teebi_free.restype = [ptr], None
lib.teebi_close.argtypes, lib.teebi_close.restype = [ptr], None

sql = b"SELECT Country, SUM(Amount) AS Total FROM 'orders.xml' GROUP BY Country ORDER BY Country"
db = lib.teebi_open()
if not db:
    raise RuntimeError("Cannot open TeeBI")
try:
    for fmt in (b"csv", b"xml", b"md"):
        result = lib.teebi_query_format(db, sql, fmt)
        if not result:
            raise RuntimeError(lib.teebi_error(db).decode())
        try:
            print(c.string_at(result).decode())
        finally:
            lib.teebi_free(result)
finally:
    lib.teebi_close(db)
