CREATE TABLE MonthlySales (SalesMonth VARCHAR(12), SalesYear INTEGER, Amount INTEGER);
INSERT INTO MonthlySales VALUES ('Jan', 2024, 10), ('Jan', 2025, 15), ('Feb', 2024, 20);

SELECT SUM(Amount) AS Total FROM MonthlySales
GROUP BY SalesMonth, SalesYear COLUMNS
ORDER BY SalesMonth DESC;
