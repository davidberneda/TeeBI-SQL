const { query } = require('teebi-sql');
const sales = [{ Country: 'UK', Amount: 10 }, { Country: 'UK', Amount: 20 }];
const result = query('SELECT Country, SUM(Amount) AS Total FROM @sales GROUP BY Country',
                     'json', { sales });
console.log(result[0].rows);
require('node:assert/strict').deepEqual(result[0].rows, [['UK', 30]]);

const filtered = query('SELECT Amount * @Factor AS Total FROM @sales WHERE Country IN (@Countries)',
                       'json', { sales, Factor: 2, Countries: ['UK', 'FR'] });
console.log(filtered[0].rows);
require('node:assert/strict').deepEqual(filtered[0].rows, [[20], [40]]);
