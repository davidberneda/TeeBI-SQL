const koffi = require('koffi');
const path = require('node:path');
const file = process.platform === 'win32' ? 'TeeBISQL.dll' : 'libTeeBISQL.so';
const lib = koffi.load(path.join(__dirname, file));
const open = lib.func('void *teebi_open(void)');
const run = lib.func('void *teebi_query_format(void *db, const char *sql, const char *format)');
const error = lib.func('const char *teebi_error(void *db)');
const free = lib.func('void teebi_free(void *result)');
const close = lib.func('void teebi_close(void *db)');

let Resolver, setResolver, fail, columns;

function initSources() {
    if (columns) return;
    Resolver = koffi.proto('int Resolver(void *user, const char *path, void *sink)');
    setResolver = lib.func('void teebi_set_resolver(void *db, Resolver *fn, void *user)');
    fail = lib.func('void teebi_source_error(void *sink, const char *message)');
    columns = ['int64_t', 'double', 'const char *', 'uint8_t', 'double'].map(type =>
        lib.func('teebi_column', 'int', ['void *', 'str', 'int', 'int', type + ' *', 'uint8_t *']));
}

function send(sink, name, values) {
    if (name.includes('\0')) throw new Error('Embedded NUL');
    const present = values.filter(x => x !== null);
    let kind;
    if (present.every(x => typeof x === 'string' && !x.includes('\0'))) kind = 3;
    else if (present.every(x => typeof x === 'boolean')) kind = 4;
    else if (present.every(Number.isSafeInteger)) kind = 1;
    else if (present.every(Number.isFinite)) kind = 2;
    else if (present.every(x => x instanceof Date && Number.isFinite(+x))) kind = 5;
    else throw new TypeError('Invalid values in ' + name);
    const data = values.map(x => x === null ? (kind === 3 ? '' : 0) :
        kind === 5 ? +x / 86400000 + 25569 : kind === 4 ? +x : x);
    return columns[kind - 1](sink, name, kind, data.length, data, values.map(x => +(x === null)));
}

function adapter(sources) {
    const lookup = new Map(Object.entries(sources).map(([k, v]) => [k.toLowerCase(), v]));
    return koffi.register((user, path, sink) => {
        try {
            const rows = lookup.get(path.toLowerCase());
            if (rows === undefined) return -1;
            if (!Array.isArray(rows)) return send(sink, 'Value', [rows]);
            if (rows[0] == null || typeof rows[0] !== 'object' || rows[0] instanceof Date)
                return send(sink, 'Value', rows);
            const keys = Object.keys(rows[0]);
            if (!keys.length || rows.some(row => Object.keys(row).length !== keys.length ||
                keys.some(key => !Object.hasOwn(row, key)))) throw new Error('Inconsistent row fields');
            for (const key of keys)
                if (send(sink, key, rows.map(row => row[key]))) return -1;
            return 0;
        } catch (e) {
            fail(sink, String(e));
            return -1;
        }
    }, koffi.pointer(Resolver));
}

exports.query = function query(sql, format = 'json', sources) {
    if (typeof sql !== 'string' || typeof format !== 'string' ||
        sql.includes('\0') || format.includes('\0')) {
        throw new TypeError('Expected strings without NUL characters');
    }
    const db = open();
    if (!db) throw new Error('Cannot open TeeBI-SQL');
    let callback;
    try {
        if (sources) {
            initSources();
            callback = adapter(sources);
            setResolver(db, callback, null);
        }
        const result = run(db, sql, format);
        if (!result) throw new Error(error(db));
        try {
            const value = koffi.decode(result, 'char', -1);
            return /^\.?json$/i.test(format.trim()) ? JSON.parse(value) : value;
        } finally {
            free(result);
        }
    } finally {
        close(db);
        if (callback) koffi.unregister(callback);
    }
};
