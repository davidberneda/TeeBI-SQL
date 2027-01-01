SELECT _filename, SUM(Amount) AS Total
FROM '*.csv'
GROUP BY _filename
ORDER BY _filename
