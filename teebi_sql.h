#ifndef TEEBI_SQL_H
#define TEEBI_SQL_H

#ifdef __cplusplus
extern "C" {
#endif
#ifdef _WIN32
#define TEEBI_CALL __cdecl
#else
#define TEEBI_CALL
#endif

typedef struct teebi_session teebi_db;
#ifdef __ANDROID__
/* Call once before teebi_open with JavaVM* and a process-lifetime global
   JNI reference to the application context. */
int TEEBI_CALL teebi_android_init(void *vm, void *context);
#endif

/* All strings are NUL-terminated UTF-8. Use one call at a time. */
teebi_db *TEEBI_CALL teebi_open(void);
void TEEBI_CALL teebi_close(teebi_db *db);

/* Return 0 on success and -1 on failure. */
int TEEBI_CALL teebi_import(teebi_db *db, const char *name, const char *path);
int TEEBI_CALL teebi_export(teebi_db *db, const char *sql, const char *path);

/* Release each successful JSON result once. NULL indicates failure. */
char *TEEBI_CALL teebi_query(teebi_db *db, const char *sql);
/* UTF-8 output. Use json, csv, tsv, txt, xml, html or md.
   Non-JSON formats require one result set. Free with teebi_free. */
char *TEEBI_CALL teebi_query_format(teebi_db *db, const char *sql, const char *format);
void TEEBI_CALL teebi_free(void *result);

/* Borrowed until the next operation on db or teebi_close. */
const char *TEEBI_CALL teebi_error(teebi_db *db);

#ifdef __cplusplus
}
#endif
#endif
