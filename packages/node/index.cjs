const koffi = require('koffi');
const path = require('node:path');
const file = process.platform === 'win32' ? 'TeeBISQL.dll' : 'libTeeBISQL.so';
const lib = koffi.load(path.join(__dirname, file));
const open = lib.func('void *teebi_open(void)');
const run = lib.func('void *teebi_query_format(void *db, const char *sql, const char *format)');
const error = lib.func('const char *teebi_error(void *db)');
const free = lib.func('void teebi_free(void *result)');
const close = lib.func('void teebi_close(void *db)');

exports.query = function query(sql, format = 'json') {
    if (typeof sql !== 'string' || typeof format !== 'string' ||
        sql.includes('\0') || format.includes('\0')) {
        throw new TypeError('Expected strings without NUL characters');
    }
    const db = open();
    if (!db) throw new Error('Cannot open TeeBI-SQL');
    try {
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
    }
};
