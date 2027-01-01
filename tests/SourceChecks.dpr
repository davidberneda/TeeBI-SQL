program SourceChecks;

{$APPTYPE CONSOLE}

uses SysUtils, Classes, BI.SQL, BI.DataItem, BI.DataSource;

var Folder,Path:String;
    Parser:TSQLParser;
    Data:TDataItem;
    Lines:TStringList;
begin
  Folder:=TBIFileSource.TempFolder;
  try
    Path:=IncludeTrailingPathDelimiter(Folder)+'day''s sales.csv';
    Lines:=TStringList.Create;
    try
      Lines.Add('City,Amount');
      Lines.Add('Paris,1');
      Lines.Add('Rome,2');
      Lines.SaveToFile(Path);
    finally
      Lines.Free;
    end;
    Parser:=TSQLParser.Create(nil,'select _filename,_row_number,City from '+QuotedStr(Path));
    try
      Data:=Parser.Calculate;
    finally
      Parser.Free;
    end;
    try
      Data.Load;
      if (Data.Count<>2) or (Data.Items[0].DataToString(0)<>ExtractFileName(Path)) or
         (Data.Items[1].DataToString(1)<>'2') then
         raise Exception.Create('Invalid provenance');
    finally
      Data.Free;
    end;
    TSQLParser.DisableRemoteFiles:=True;
    try
      Data:=TSQLParser.ReadTable('http://127.0.0.1:1/data.csv');
      Data.Free;
      raise Exception.Create('Remote access was enabled');
    except
      on E:ESQLParser do
        if E.Message<>'Remote files are disabled' then raise;
    end;
    WriteLn('Native parser checks passed');
  finally
    TBIFileSource.DeleteFolder(Folder);
  end;
  if DirectoryExists(Folder) then raise Exception.Create('Temporary folder still exists');
end.
