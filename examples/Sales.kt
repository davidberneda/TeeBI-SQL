fun main() {
    val sql = "SELECT SUM(Amount) AS total FROM 'sales.csv'"
    println(Sales.query(sql.encodeToByteArray()).decodeToString())
}
