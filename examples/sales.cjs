const koffi = require('koffi');
const path = require('node:path');
const file = { win32: 'TeeBISQL.dll', darwin: 'libTeeBISQL.dylib' };
const lib = koffi.load(path.resolve(file[process.platform] || 'libTeeBISQL.so'));
const open = lib.func('void *teebi_open(void)');
const query = lib.func('void *teebi_query(void *db, const char *sql)');
const error = lib.func('const char *teebi_error(void *db)');
const free = lib.func('void teebi_free(void *result)');
const close = lib.func('void teebi_close(void *db)');

const db = open();
if (!db) throw new Error('Cannot open TeeBI');
try {
    const result = query(db, process.argv.includes("--files")
        ? require("node:fs").readFileSync("sources.sql", "utf8")
        : "SELECT SUM(Amount) AS total FROM 'sales.csv'");
    if (!result) throw new Error(error(db));
    try {
        console.log(koffi.decode(result, 'char', -1));
    } finally {
        free(result);
    }
} finally {
    close(db);
}
