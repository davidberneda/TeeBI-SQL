"""Run trusted SQL against local files using TeeBI-SQL."""
import ctypes as c
import json
import sys
from pathlib import Path
from threading import Lock

_lib = c.CDLL(str(Path(__file__).with_name(
    "TeeBISQL.dll" if sys.platform == "win32" else "libTeeBISQL.so")))
_lock = Lock()


def _bind(name, result, *args):
    fn = getattr(_lib, "teebi_" + name)
    fn.argtypes, fn.restype = args, result
    return fn


_ptr, _text = c.c_void_p, c.c_char_p
_open = _bind("open", _ptr)
_query = _bind("query_format", _ptr, _ptr, _text, _text)
_error = _bind("error", _text, _ptr)
_free = _bind("free", None, _ptr)
_close = _bind("close", None, _ptr)


def query(sql: str, format: str = "json"):
    """Run a script in a fresh session. Return result sets or formatted text."""
    if "\0" in sql or "\0" in format:
        raise ValueError("Embedded NUL")
    with _lock:
        db = _open()
        if not db:
            raise RuntimeError("Cannot open TeeBI-SQL")
        try:
            data = _query(db, sql.encode(), format.encode())
            if not data:
                raise ValueError((_error(db) or b"Query failed").decode())
            try:
                value = c.string_at(data).decode()
            finally:
                _free(data)
        finally:
            _close(db)
    return json.loads(value) if format.strip().lower() in ("json", ".json") else value
