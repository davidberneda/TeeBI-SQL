program QuerySources;

{$APPTYPE CONSOLE}

uses SysUtils, BI.SQL, BI.DataItem;

var Parser:TSQLParser;
    Data:TDataItem;
    Row,Col:Integer;
begin
  if ParamCount<>1 then
  begin
    WriteLn('Usage: QuerySources "sales/**/*.csv"');
    Halt(2);
  end;
  Parser:=TSQLParser.Create(nil,'select * from '+QuotedStr(ParamStr(1)));
  try
    Data:=Parser.Calculate;
  finally
    Parser.Free;
  end;
  if Data=nil then Halt(1);
  try
    Data.Load;
    for Row:=0 to Data.Count-1 do
    begin
      for Col:=0 to Data.Items.Count-1 do
      begin
        if Col>0 then Write(#9);
        Write(Data.Items[Col].DataToString(Row));
      end;
      WriteLn;
    end;
  finally
    Data.Free;
  end;
end.
