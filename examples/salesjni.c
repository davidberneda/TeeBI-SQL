#include <jni.h>
#include <stdlib.h>
#include <string.h>
#include "teebi_sql.h"

JNIEXPORT jbyteArray JNICALL Java_Sales_query(JNIEnv *env, jclass cls, jbyteArray input) {
    (void)cls;
    jsize n = (*env)->GetArrayLength(env, input);
    char *sql = calloc((size_t)n + 1, 1);
    if (!sql) {
        (*env)->ThrowNew(env, (*env)->FindClass(env, "java/lang/OutOfMemoryError"), "SQL");
        return NULL;
    }
    (*env)->GetByteArrayRegion(env, input, 0, n, (jbyte *)sql);
    teebi_db *db = teebi_open();
    char *json = db ? teebi_query(db, sql) : NULL;
    free(sql);
    jbyteArray result = NULL;
    if (json) {
        jsize size = (jsize)strlen(json);
        result = (*env)->NewByteArray(env, size);
        if (result) (*env)->SetByteArrayRegion(env, result, 0, size, (jbyte *)json);
        teebi_free(json);
    } else {
        (*env)->ThrowNew(env, (*env)->FindClass(env, "java/lang/IllegalStateException"),
                         db ? teebi_error(db) : "Cannot open TeeBI");
    }
    if (db) teebi_close(db);
    return result;
}
