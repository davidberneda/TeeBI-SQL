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


_resolver = c.CFUNCTYPE(c.c_int, _ptr, _text, _ptr)


def _utf8(value):
    if "\0" in value:
        raise ValueError("Embedded NUL")
    return value.encode()


def _send(column, sink, name, values):
    from datetime import date, datetime
    types = {type(x) for x in values if x is not None}
    kind, dtype = 3, _text
    if types == {bool}:
        kind, dtype = 4, c.c_ubyte
    elif types == {int}:
        kind, dtype = 1, c.c_int64
        if any(x is not None and not -2**63 <= x < 2**63 for x in values):
            raise OverflowError(name)
    elif types and types <= {float, int}:
        kind, dtype = 2, c.c_double
    elif types and types <= {date, datetime}:
        kind, dtype = 5, c.c_double
        epoch = datetime(1899, 12, 30)
        values = [None if x is None else
                  ((x if isinstance(x, datetime) else datetime.combine(x, datetime.min.time()))
                   - epoch).total_seconds() / 86400 for x in values]
    elif types <= {str}:
        values = [None if x is None else _utf8(x) for x in values]
    else:
        raise TypeError("Incompatible values in " + name)
    n = len(values)
    missing = (c.c_ubyte * n)(*(x is None for x in values))
    data = (dtype * n)(*(x if x is not None else (b"" if kind == 3 else 0) for x in values))
    return column(sink, _utf8(name), kind, n, data, missing)


def _adapter(sources):
    column = _bind("column", c.c_int, _ptr, _text, c.c_int, c.c_int, _ptr, _ptr)
    fail = _bind("source_error", None, _ptr, _text)
    lookup = {name.casefold(): rows for name, rows in sources.items()}

    @_resolver
    def resolve(user, path, sink):
        try:
            key = path.decode().casefold()
            if key not in lookup:
                return -1
            rows = lookup[key]
            if isinstance(rows, str) or not hasattr(rows, "__len__"):
                return _send(column, sink, "Value", [rows])
            if len(rows) and isinstance(rows[0], dict):
                keys = rows[0].keys()
                if not keys or any(row.keys() != keys for row in rows):
                    raise ValueError("Inconsistent row fields")
                for name in keys:
                    if _send(column, sink, name, [row[name] for row in rows]):
                        return -1
                return 0
            return _send(column, sink, "Value", rows)
        except BaseException as exc:
            fail(sink, str(exc).encode(errors="replace"))
            return -1
    return resolve


def query(sql: str, format: str = "json", *, sources=None):
    """Run a script in a fresh session. Return result sets or formatted text."""
    if "\0" in sql or "\0" in format:
        raise ValueError("Embedded NUL")
    with _lock:
        db = _open()
        if not db:
            raise RuntimeError("Cannot open TeeBI-SQL")
        try:
            if sources:
                callback = _adapter(sources)
                _bind("set_resolver", None, _ptr, _resolver, _ptr)(db, callback, None)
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
