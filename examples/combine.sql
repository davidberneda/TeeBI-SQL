CREATE TABLE Combined (Country TEXT, Amount REAL);
INSERT INTO Combined SELECT Country, Amount FROM 'sales.csv';
INSERT INTO Combined SELECT Country, Amount FROM 'extra.json';
SELECT Country, SUM(Amount) AS total FROM Combined GROUP BY Country ORDER BY Country;
