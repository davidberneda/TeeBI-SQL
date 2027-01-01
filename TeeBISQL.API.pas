{ Copyright 2026 by Steema Software }

unit TeeBISQL.API;

interface

uses {$IFDEF FPC}SysUtils,{$ELSE}System.SysUtils,{$ENDIF} BI.SQL.Script;

type
  TSession=class(TSQLScript)
    Error:UTF8String;
    procedure Fail(const E:Exception);
  end;

function teebi_open:TSession; cdecl;
function teebi_import(DB:TSession; Name,Path:PAnsiChar):Integer; cdecl;
function teebi_query_format(DB:TSession; SQL,FormatName:PAnsiChar):PAnsiChar; cdecl;
function teebi_query(DB:TSession; SQL:PAnsiChar):PAnsiChar; cdecl;
function teebi_export(DB:TSession; SQL,Path:PAnsiChar):Integer; cdecl;
function teebi_error(DB:TSession):PAnsiChar; cdecl;
procedure teebi_free(P:Pointer); cdecl;
procedure teebi_close(DB:TSession); cdecl;

implementation

procedure TSession.Fail(const E:Exception);
begin
  Error:=UTF8String(E.Message);
end;

function Input(P:PAnsiChar):string;
begin
  if P=nil then raise Exception.Create('Missing argument');
  {$IFDEF FPC}
  Result:=UTF8String(P);
  {$ELSE}
  Result:=UTF8ToString(P);
  {$ENDIF}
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

function teebi_query_format(DB:TSession; SQL,FormatName:PAnsiChar):PAnsiChar; cdecl;
var Bytes:UTF8String;
begin
  Result:=nil;
  if DB=nil then Exit;
  try
    DB.Error:='';
    Bytes:=UTF8String(DB.QueryText(Input(SQL),Input(FormatName)));
    GetMem(Result,NativeInt(Length(Bytes))+1);
    if Length(Bytes)>0 then Move(Bytes[1],Result^,Length(Bytes));
    Result[Length(Bytes)]:=#0;
  except
    on E:Exception do DB.Fail(E);
  end;
end;

function teebi_query(DB:TSession; SQL:PAnsiChar):PAnsiChar; cdecl;
begin
  Result:=teebi_query_format(DB,SQL,'json');
end;

function teebi_export(DB:TSession; SQL,Path:PAnsiChar):Integer; cdecl;
begin
  Result:=-1;
  if DB=nil then Exit;
  try
    DB.Error:='';
    DB.ExportFile(Input(SQL),Input(Path));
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

end.
