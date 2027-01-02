using System;
using System.Collections;
using System.Collections.Generic;
using TeeBI;

var sales = new[] { new { Country = "UK", Amount = 10 }, new { Country = "UK", Amount = 20 } };
var result = Sql.Query("SELECT Country, SUM(Amount) AS Total FROM @sales GROUP BY Country",
    new Dictionary<string, IEnumerable> { ["sales"] = sales });
Console.WriteLine(result);
if (!result.Contains("[\"UK\",30]")) throw new Exception(result);

var filtered = Sql.Query("SELECT Amount * @Factor AS Total FROM @sales WHERE Country IN (@Countries)",
    new Dictionary<string, object> { ["sales"] = sales, ["Factor"] = 2, ["Countries"] = new[] { "UK", "FR" } });
Console.WriteLine(filtered);
if (!filtered.Contains("[[20],[40]]")) throw new Exception(filtered);
