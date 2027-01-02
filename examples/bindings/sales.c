#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "teebi_sql.h"

static int TEEBI_CALL resolve(void *user, const char *path, void *sink) {
    const char *countries[] = {"UK", "UK"};
    if (strcmp(path, "sales")) return -1;
    if (teebi_column(sink, "Country", TEEBI_TEXT, 2, countries, NULL)) return -1;
    return teebi_column(sink, "Amount", TEEBI_INT64, 2, user, NULL);
}

int main(void) {
    int64_t amounts[] = {10, 20};
    teebi_db *db = teebi_open();
    if (!db) return 1;
    teebi_set_resolver(db, resolve, amounts);
    char *result = teebi_query(db, "SELECT Country, SUM(Amount) AS Total FROM @sales GROUP BY Country");
    puts(result ? result : teebi_error(db));
    int ok = result && strstr(result, "[\"UK\",30]");
    if (result) teebi_free(result);
    teebi_close(db);
    return !ok;
}
