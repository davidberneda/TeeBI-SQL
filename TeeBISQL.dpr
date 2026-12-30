{ Copyright 2026 by Steema Software }

library TeeBISQL;

{$IFDEF ANDROID}{$E so}{$ENDIF}

uses SysUtils, Classes, Math, IOUtils, BI.Arrays, BI.CSV, BI.JSON, BI.DataItem, BI.SQL.Script;

procedure Quoted(const B:TStringBuilder; const S:string);
var C:Char;
begin
  B.Append('"');
  for C in S do
    case C of
      '"','\': B.Append('\').Append(C);
      #0..#31: B.Append('\u').Append(IntToHex(Ord(C),4));
    else
      B.Append(C);
    end;
  B.Append('"');
end;

procedure Number(const B:TStringBuilder; const X:Extended);
begin
  if IsNan(X) or IsInfinite(X) then B.Append('null')
  else B.Append(FloatToStrF(X,ffGeneral,17,0,TFormatSettings.Invariant));
end;

procedure AppendResult(const B:TStringBuilder; const Data:TDataItem);
var I,J:NativeInt;
    Col:TDataItem;
begin
  if B.Length>1 then B.Append(',');
  B.Append('{"columns":[');
  for J:=0 to Data.Items.Count-1 do
  begin
    if J>0 then B.Append(',');
    Quoted(B,Data.Items[J].Name);
  end;
  B.Append('],"rows":[');
  for I:=0 to Data.Count-1 do
  begin
    if I>0 then B.Append(',');
    B.Append('[');
    for J:=0 to Data.Items.Count-1 do
    begin
      if J>0 then B.Append(',');
      Col:=Data.Items[J];
      if Col.Missing[I] then B.Append('null')
      else case Col.Kind of
        dkInt32,dkInt64: B.Append(Col.DataToString(I));
        dkSingle: Number(B,Col.SingleData[I]);
        dkDouble: Number(B,Col.DoubleData[I]);
        dkExtended: Number(B,Col.ExtendedData[I]);
        dkDateTime: Quoted(B,TSQLScript.ISOText(Col.DateTimeData[I]));
        dkBoolean: if Col.BooleanData[I] then B.Append('true') else B.Append('false');
      else
        Quoted(B,Col.DataToString(I));
      end;
    end;
    B.Append(']');
  end;
  B.Append(']}');
end;

type
  TSession=class(TSQLScript)
    Error:UTF8String;
    procedure Fail(const E:Exception);
  end;

procedure TSession.Fail(const E:Exception);
begin
  Error:=UTF8String(E.Message);
end;

function Input(P:PAnsiChar):string;
begin
  if P=nil then raise Exception.Create('Missing argument');
  Result:=UTF8ToString(P);
end;

function teebi_open:TSession; cdecl;
begin
  try
    Result:=TSession.Create;
    Result.LocalOnly:=True;
  except
    Result:=nil;
  end;
end;

function teebi_import(DB:TSession; Name,Path:PAnsiChar):Integer; cdecl;
begin
  Result:=-1;
  if DB=nil then Exit;
  try
    DB.Error:='';
    DB.ImportFile(Input(Name),Input(Path));
    Result:=0;
  except
    on E:Exception do DB.Fail(E);
  end;
end;

function teebi_query(DB:TSession; SQL:PAnsiChar):PAnsiChar; cdecl;
var B:TStringBuilder;
    Bytes:UTF8String;
begin
  Result:=nil;
  if DB=nil then Exit;
  try
    DB.Error:='';
    B:=TStringBuilder.Create;
    try
      B.Append('[');
      DB.Run(Input(SQL),
        procedure(const Data:TDataItem)
        begin
          AppendResult(B,Data);
        end);
      Bytes:=UTF8String(B.Append(']').ToString);
      GetMem(Result,NativeInt(Length(Bytes))+1);
      Move(Bytes[1],Result^,Length(Bytes));
      Result[Length(Bytes)]:=#0;
    finally
      B.Free;
    end;
  except
    on E:Exception do DB.Fail(E);
  end;
end;

function teebi_export(DB:TSession; SQL,Path:PAnsiChar):Integer; cdecl;
var FileName,Ext,Content:string;
    Seen:Boolean;
begin
  Result:=-1;
  if DB=nil then Exit;
  try
    DB.Error:='';
    FileName:=Input(Path);
    Ext:=ExtractFileExt(FileName);
    Seen:=False;
    DB.Run(Input(SQL),
      procedure(const Data:TDataItem)
      begin
        if Seen then raise Exception.Create('Expected one result set');
        Seen:=True;
        if SameText(Ext,'.csv') then Content:=TBICSVExport.AsString(Data)
        else if SameText(Ext,'.json') then Content:=TBIJSONExport.AsString(Data,False)
        else raise Exception.Create('Expected .csv or .json');
      end);
    if not Seen then raise Exception.Create('Expected one result set');
    TFile.WriteAllText(FileName,Content,TEncoding.UTF8);
    Result:=0;
  except
    on E:Exception do DB.Fail(E);
  end;
end;

function teebi_error(DB:TSession):PAnsiChar; cdecl;
begin
  if DB=nil then Result:=nil else Result:=PAnsiChar(DB.Error);
end;

procedure teebi_free(P:Pointer); cdecl;
begin
  FreeMem(P);
end;

procedure teebi_close(DB:TSession); cdecl;
begin
  DB.Free;
end;

exports teebi_open, teebi_import, teebi_query, teebi_export,
        teebi_error, teebi_free, teebi_close;

begin
  IsMultiThread:=True;
end.
