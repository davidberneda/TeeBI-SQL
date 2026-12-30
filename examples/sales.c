#include <stdio.h>
#include "teebi_sql.h"

int main(void) {
    teebi_db *db = teebi_open();
    if (!db) return 1;
    char *result = NULL;
    if (teebi_import(db, "Sales", "sales.csv") == 0)
        result = teebi_query(db, "SELECT SUM(Amount) AS total FROM Sales");
    int status = result ? 0 : 1;
    if (result) {
        puts(result);
        teebi_free(result);
    } else {
        fprintf(stderr, "%s\n", teebi_error(db));
    }
    teebi_close(db);
    return status;
}
