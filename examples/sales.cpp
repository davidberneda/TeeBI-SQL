#include <iostream>
#include <memory>
#include "teebi_sql.h"

int main() {
    std::unique_ptr<teebi_db, decltype(&teebi_close)> db(teebi_open(), teebi_close);
    if (!db) return 1;
    const char *sql = "SELECT SUM(Amount) AS total FROM 'sales.csv'";
    std::unique_ptr<char, decltype(&teebi_free)> result(teebi_query(db.get(), sql), teebi_free);
    if (!result) {
        std::cerr << teebi_error(db.get()) << '\n';
        return 1;
    }
    std::cout << result.get() << '\n';
}
