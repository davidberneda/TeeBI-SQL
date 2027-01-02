program Sales;
{$IFDEF FPC}{$mode delphiunicode}{$ELSE}{$APPTYPE CONSOLE}{$ENDIF}
uses {$IFDEF FPC}{$IFDEF UNIX}cwstring,{$ENDIF}Classes,{$ELSE}System.Classes,{$ENDIF}
     TeeBISQL.Client;
type TAmounts = array of Integer;
var SQL: TTeeBISQL;
    Amounts: TAmounts;
    Countries: TStringList;
begin
  SQL := TTeeBISQL.Create;
  Countries := TStringList.Create;
  try
    Countries.Add('UK');
    Countries.Add('UK');
    SetLength(Amounts,2);
    Amounts[0] := 10;
    Amounts[1] := 20;
    SQL.Bind('Countries',Countries);
    SQL.Bind<TAmounts>('Amounts',Amounts);
    Writeln(SQL.Query('SELECT Text, COUNT(*) AS Sales FROM @Countries GROUP BY Text'));
    Writeln(SQL.Query('SELECT SUM(Value) AS Total FROM @Amounts'));
  finally
    SQL.Free;
    Countries.Free;
  end;
end.
