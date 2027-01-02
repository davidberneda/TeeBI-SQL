import teebi

sales = [{"Country": "UK", "Amount": 10}, {"Country": "UK", "Amount": 20}]
result = teebi.query("SELECT Country, SUM(Amount) AS Total FROM @sales GROUP BY Country",
                     sources={"sales": sales})
print(result)
assert result[0]["rows"] == [["UK", 30]]

filtered = teebi.query("SELECT Amount * @Factor AS Total FROM @sales WHERE Country IN (@Countries)",
                       sources={"sales": sales, "Factor": 2, "Countries": ["UK", "FR"]})
print(filtered)
assert filtered[0]["rows"] == [[20], [40]]
