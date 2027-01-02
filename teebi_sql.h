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
/* Static version string, valid while the library is loaded. Do not free. */
const char *TEEBI_CALL teebi_version(void);
teebi_db *TEEBI_CALL teebi_open(void);
void TEEBI_CALL teebi_close(teebi_db *db);

/* The resolver runs synchronously once per @path per statement. Path excludes @.
   Return 0 after submitting columns, -1 on failure. Never retain the sink.
   Values (int64, double, string pointers, uint8 or double) are copied before teebi_column returns. All columns have the same
   row count. Optional missing bytes are nonzero for NULL. Dates are Delphi
   TDateTime doubles (days from 1899-12-30). Text is const char *[]. */
enum teebi_kind { TEEBI_INT64=1, TEEBI_DOUBLE, TEEBI_TEXT, TEEBI_BOOL, TEEBI_DATE };
typedef int (TEEBI_CALL *teebi_resolver)(void *user, const char *path, void *sink);
void TEEBI_CALL teebi_set_resolver(teebi_db *db, teebi_resolver fn, void *user);
int TEEBI_CALL teebi_column(void *sink, const char *name, int kind, int count,
                            const void *values, const unsigned char *missing);
/* Select an already submitted column for IN (@source) on multi-column data. */
int TEEBI_CALL teebi_list_column(void *sink, const char *name);
void TEEBI_CALL teebi_source_error(void *sink, const char *message);

/* Session-local scalar @functions. During preparation the resolver receives
   the name without @ and calls teebi_define_function once per call site.
   Kinds use enum teebi_kind. The signature is copied. Keep the callback and
   context alive until the query completes. No re-entry on the same session.
   Arguments are borrowed pointers to int64, double, UTF-8 bytes, uint8 or
   date double. SQL NULL skips the callback and propagates NULL. Return once
   with teebi_function_result. A null data pointer means SQL NULL. A non-null
   UTF-8 error aborts the statement. All returned data is copied immediately. */
typedef void (TEEBI_CALL *teebi_scalar)(void *context, const void *const *args, void *sink);
void TEEBI_CALL teebi_set_function_resolver(teebi_db *db, teebi_resolver fn, void *user);
int TEEBI_CALL teebi_define_function(void *sink, int count, const int *types,
                                     int result_kind, teebi_scalar fn, void *context);
void TEEBI_CALL teebi_function_result(void *sink, const void *data, const char *error);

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
