const { query } = require('teebi-sql');
const sales = [{ Country: 'UK', Amount: 10 }, { Country: 'UK', Amount: 20 }];
const result = query('SELECT Country, SUM(Amount) AS Total FROM @sales GROUP BY Country',
                     'json', { sales });
console.log(result[0].rows);
require('node:assert/strict').deepEqual(result[0].rows, [['UK', 30]]);
