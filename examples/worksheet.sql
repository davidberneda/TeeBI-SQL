SELECT Country, SUM(Amount) AS Total
FROM 'https://berneda.com/teebi-sql/samples/sales.xlsx/Sheet1'
GROUP BY Country
ORDER BY Country;
