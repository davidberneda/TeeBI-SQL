SELECT r.Region, SUM(o.Amount) AS Total
FROM 'orders.xml' o
JOIN 'regions.md' r ON o.id = r.ID
GROUP BY r.Region
ORDER BY r.Region;
