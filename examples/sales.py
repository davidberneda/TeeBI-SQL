import ctypes as c
import sys
from pathlib import Path

filename = {"win32": "TeeBISQL.dll", "darwin": "libTeeBISQL.dylib"}.get(
    sys.platform, "libTeeBISQL.so")
lib = c.CDLL(str(Path(filename).resolve()))
ptr = c.c_void_p
lib.teebi_open.argtypes, lib.teebi_open.restype = [], ptr
lib.teebi_query.argtypes, lib.teebi_query.restype = [ptr, c.c_char_p], ptr
lib.teebi_error.argtypes, lib.teebi_error.restype = [ptr], c.c_char_p
lib.teebi_free.argtypes, lib.teebi_free.restype = [ptr], None
lib.teebi_close.argtypes, lib.teebi_close.restype = [ptr], None


def query(sql):
    db = lib.teebi_open()
    if not db:
        raise RuntimeError("Cannot open TeeBI")
    try:
        result = lib.teebi_query(db, sql.encode())
        if not result:
            raise RuntimeError(lib.teebi_error(db).decode())
        try:
            return c.string_at(result).decode()
        finally:
            lib.teebi_free(result)
    finally:
        lib.teebi_close(db)


if __name__ == "__main__":
    print(query("SELECT SUM(Amount) AS total FROM 'sales.csv'"))
