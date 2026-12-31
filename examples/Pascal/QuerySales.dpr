program QuerySales;

{$IFDEF FPC}{$mode delphiunicode}{$ELSE}{$APPTYPE CONSOLE}{$ENDIF}

uses TeeBISQL.Client in 'TeeBISQL.Client.pas';

var DB: TTeeBISQL;
begin
  DB := TTeeBISQL.Create;
  try
    DB.Import('Sales', 'sales.csv');
    Writeln(DB.Query('SELECT Country, SUM(Amount) AS Total FROM Sales ' +
                     'GROUP BY Country ORDER BY Country', 'csv'));
  finally
    DB.Free;
  end;
end.
