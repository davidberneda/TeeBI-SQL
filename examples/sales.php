<?php
$file = match (PHP_OS_FAMILY) {
    'Windows' => 'TeeBISQL.dll',
    'Darwin' => 'libTeeBISQL.dylib',
    default => 'libTeeBISQL.so',
};
$lib = FFI::cdef('
    void *teebi_open(void);
    char *teebi_query(void *db, const char *sql);
    const char *teebi_error(void *db);
    void teebi_free(void *result);
    void teebi_close(void *db);
', __DIR__ . DIRECTORY_SEPARATOR . $file);

$db = $lib->teebi_open();
if (!$db) throw new RuntimeException('Cannot open TeeBI');
try {
    $result = $lib->teebi_query($db, "SELECT SUM(Amount) AS total FROM 'sales.csv'");
    if (!$result) throw new RuntimeException($lib->teebi_error($db));
    try {
        echo FFI::string($result), PHP_EOL;
    } finally {
        $lib->teebi_free($result);
    }
} finally {
    $lib->teebi_close($db);
}
