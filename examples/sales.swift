import Foundation

func sales() throws {
    guard let db = teebi_open() else { throw SalesError.message("Cannot open TeeBI") }
    defer { teebi_close(db) }

    let sql = "SELECT SUM(Amount) AS total FROM 'sales.csv'"
    guard let result = teebi_query(db, sql) else {
        throw SalesError.message(String(cString: teebi_error(db)))
    }
    defer { teebi_free(result) }
    print(String(cString: result))
}

enum SalesError: Error {
    case message(String)
}

try sales()
