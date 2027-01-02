const get = id => document.getElementById(id);
const sql = get('sql');
const base = 'https://github.com/Steema/TeeBI/tree/master/sampledata';
const formats = {csv:'CSV',json:'JSON',xlsx:'Excel',xml:'XML',join:'CSV + JSON',restaurants:'NYC restaurants',files:'Multiple CSVs'};
let current, template, request = 0;
function select(kind) {
  current = kind;
  const join = kind === 'join', ny = kind === 'restaurants';
  template = ny ? "SELECT borough, COUNT(*) AS Places\nFROM 'Restaurants.bi'\nGROUP BY borough\nHAVING COUNT(*) >= #\nORDER BY borough" :
    kind === 'files' ? "SELECT _filename, SUM(Amount) AS Total\nFROM '*.csv'\nWHERE Amount >= #\nGROUP BY _filename\nORDER BY _filename" :
    join ? "SELECT c.Name, SUM(s.Amount) AS Total\nFROM 'orders.csv' s\nJOIN 'customers.json' c ON s.CustomerID = c.ID\nWHERE s.Amount >= #\nGROUP BY c.Name\nHAVING SUM(s.Amount) > 0\nORDER BY c.Name" :
    "SELECT Country, SUM(Amount) AS Total\nFROM 'sales."+kind+"'\nWHERE Amount >= #\nGROUP BY Country\nHAVING SUM(Amount) > 0\nORDER BY Country";
  sql.value = template.replace('#','0');
  for (const button of get('tabs').children) button.setAttribute('aria-pressed',button.dataset.kind === kind);
  get('files').replaceChildren();
  for (const name of ny ? ['Restaurants.bi + Restaurants.databi'] : kind === 'files' ? ['orders.csv','sales.csv'] : join ? ['orders.csv','customers.json'] : ['sales.'+kind]) {
    const a = document.createElement('a');
    a.href = ny ? base : 'samples/'+name;
    if (!ny) a.download = name;
    a.textContent = name;
    get('files').append(a);
  }
  run();
}
function snippet() {
  const q = sql.value.replaceAll('\\', '\\\\');
  const python = '"""' + q.replaceAll('"', '\\"') + '"""';
  const node = '`' + q.replaceAll('`', '\\`').replaceAll('${', '\\${') + '`';
  const csharp = '@"' + sql.value.replaceAll('"', '""') + '"';
  const pascal = sql.value.split(/\r?\n/).map(line => "'" + line.replaceAll("'", "''") + "'").join(' + #10 +\n      ');
  get('snippet').textContent = [
    'import teebi\n\nsql = '+python+'\nprint(teebi.query(sql)[0]["rows"])',
    "const { query } = require('teebi-sql');\n\nconst sql = "+node+";\nconsole.log(query(sql)[0].rows);",
    'var sql = '+csharp+';\nConsole.WriteLine(TeeBI.Sql.Query(sql));',
    `program QueryFiles;
{$IFDEF FPC}{$mode delphiunicode}{$ELSE}{$APPTYPE CONSOLE}{$ENDIF}
uses TeeBISQL.Client;

var DB: TTeeBISQL;
begin
  DB := TTeeBISQL.Create;
  try
    Writeln(DB.Query(
      ${pascal}));
  finally
    DB.Free;
  end;
end.`
  ][get('lang').selectedIndex];
}
async function run() {
  const id = ++request;
  get('output').replaceChildren();
  const min = sql.value.match(/>=\s*([0-9]{1,3})\b/)?.[1];
  const clean = s => s.trim().replace(/;$/, '').trim().replace(/\s+/g,' ');
  if (!min || clean(sql.value) !== clean(template.replace('#',min))) {
    get('status').textContent = 'Only the number after >= can change. Select a tab to reset.';
    return;
  }
  snippet();
  get('status').textContent = 'Running…';
  try {
    const response = await fetch('query.php?kind='+current+'&min='+min);
    if (!response.ok) throw Error();
    const data = await response.json();
    if (id !== request) return;
    get('status').textContent = 'Results · '+data.rows.length+' rows';
    [data.columns,...data.rows].forEach((row,i)=>{
      const tr = get('output').insertRow();
      for (const value of row) {
        const cell = document.createElement(i ? 'td':'th');
        cell.textContent = value;
        tr.append(cell);
      }
    });
  } catch {
    if (id === request) get('status').textContent = 'Query unavailable. Please try again.';
  }
}
for (const [kind,label] of Object.entries(formats)) {
  const button = document.createElement('button');
  button.textContent = label;
  button.dataset.kind = kind;
  button.onclick = () => select(kind);
  get('tabs').append(button);
}
get('run').onclick = run;
get('lang').onchange = snippet;
sql.oninput = () => {
  request++;
  get('status').textContent = 'Run to update results';
  get('output').replaceChildren();
};
sql.onkeydown = e => {
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); run(); }
};
select('csv');
