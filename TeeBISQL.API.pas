{ Copyright 2026 by Steema Software }

unit TeeBISQL.API;

interface

uses {$IFDEF FPC}SysUtils,{$ELSE}System.SysUtils,{$ENDIF} BI.DataItem, BI.SQL, BI.Arrays, BI.SQL.Script;

type
  TResolver=function(User:Pointer; Path:PAnsiChar; Sink:Pointer):Integer; cdecl;
  TSession=class(TSQLScript)
    Resolver:TResolver;
    User:Pointer;
    Error:UTF8String;
    function ReadVariable(const Path:String):TDataItem; override;
    procedure Fail(const E:Exception);
  end;

procedure teebi_set_resolver(DB:TSession; Fn:TResolver; User:Pointer); cdecl;
function teebi_list_column(Sink:Pointer; Name:PAnsiChar):Integer; cdecl;
procedure teebi_source_error(Sink:Pointer; Message:PAnsiChar); cdecl;
function teebi_column(Sink:Pointer; Name:PAnsiChar; Kind,Count:Integer;
                      Values,Missing:Pointer):Integer; cdecl;
function teebi_version:PAnsiChar; cdecl;
function teebi_open:TSession; cdecl;
function teebi_import(DB:TSession; Name,Path:PAnsiChar):Integer; cdecl;
function teebi_query_format(DB:TSession; SQL,FormatName:PAnsiChar):PAnsiChar; cdecl;
function teebi_query(DB:TSession; SQL:PAnsiChar):PAnsiChar; cdecl;
function teebi_export(DB:TSession; SQL,Path:PAnsiChar):Integer; cdecl;
function teebi_error(DB:TSession):PAnsiChar; cdecl;
procedure teebi_free(P:Pointer); cdecl;
procedure teebi_close(DB:TSession); cdecl;

implementation

uses BI.Expression, BI.Expressions;

const EngineVersion = '0.7.0-dev';

function teebi_version:PAnsiChar; cdecl;
begin
  Result:=EngineVersion;
end;

type
  TVersionExpression=class(TParameterExpression)
  protected
    function ResultClass:TExpressionClass; override;
    procedure SetExpression(const Value:TExpression); override;
  public
    class function FromString(const S:String):TParameterExpression; override;
    function ToString:String; override;
    function Value:TData; override;
  end;

class function TVersionExpression.FromString(const S:String):TParameterExpression;
begin
  if SameText(S,'version') then Result:=TVersionExpression.Create
  else Result:=nil;
end;

procedure TVersionExpression.SetExpression(const Value:TExpression);
begin
  inherited;
  if (FParams=nil) or (FParams.Count<>0) then
    raise ESQLParser.Create('version() takes no arguments');
end;

function TVersionExpression.ResultClass:TExpressionClass;
begin
  Result:=TTextExpression;
end;

function TVersionExpression.ToString:String;
begin
  Result:='version()';
end;

function TVersionExpression.Value:TData;
begin
  Result:=EngineVersion;
end;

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

type
  PSource=^TSource;
  TSource=record
    Data:TSQLVariableTable;
    Error:String;
  end;

procedure teebi_set_resolver(DB:TSession; Fn:TResolver; User:Pointer); cdecl;
begin
  if DB=nil then Exit;
  DB.Resolver:=Fn;
  DB.User:=User;
end;

function teebi_list_column(Sink:Pointer; Name:PAnsiChar):Integer; cdecl;
var Table:TSQLVariableTable;
begin
  Result:=-1;
  if Sink=nil then Exit;
  try
    Table:=PSource(Sink)^.Data;
    Table.ListColumn:=Table.Items.Find(Input(Name));
    if Table.ListColumn=nil then raise Exception.Create('Unknown list column');
    Result:=0;
  except
    on E:Exception do PSource(Sink)^.Error:=E.Message;
  end;
end;

procedure teebi_source_error(Sink:Pointer; Message:PAnsiChar); cdecl;
begin
  if (Sink<>nil) and (Message<>nil) then PSource(Sink)^.Error:=Input(Message);
end;

function teebi_column(Sink:Pointer; Name:PAnsiChar; Kind,Count:Integer;
                      Values,Missing:Pointer):Integer; cdecl;
const Kinds:array[1..5] of TDataKind=(dkInt64,dkDouble,dkText,dkBoolean,dkDateTime);
var Table,Col:TDataItem;
    I:Integer;
    Title:String;
    V:PByte;
begin
  Result:=-1;
  if (Sink=nil) or (PSource(Sink)^.Error<>'') then Exit;
  try
    Table:=PSource(Sink)^.Data;
    Title:=Input(Name);
    if (Title='') or (Table.Items.Find(Title)<>nil) or
       (Kind<1) or (Kind>5) or (Count<0) or ((Count>0) and (Values=nil)) then
      raise Exception.Create('Invalid source column: '+Title);
    if Table.Items.Count=0 then Table.Resize(Count)
    else if Table.Count<>Count then raise Exception.Create('Column length mismatch: '+Title);
    Col:=Table.Items.Add(Title,Kinds[Kind]);
    Col.Resize(Count);
    V:=Values;
    for I:=0 to Count-1 do
      if (Missing<>nil) and (PByte(Missing)[I]<>0) then Col.Missing[I]:=True
      else case Kind of
        1: Col.Int64Data[I]:=PInt64(@V[NativeInt(I)*8])^;
        2: Col.DoubleData[I]:=PDouble(@V[NativeInt(I)*8])^;
        3: Col.TextData[I]:=Input(PPAnsiChar(@V[NativeInt(I)*SizeOf(Pointer)])^);
        4: Col.BooleanData[I]:=V[I]<>0;
        5: Col.DateTimeData[I]:=PDouble(@V[NativeInt(I)*8])^;
      end;
    Result:=0;
  except
    on E:Exception do PSource(Sink)^.Error:=E.Message;
  end;
end;

function TSession.ReadVariable(const Path:String):TDataItem;
var Source:TSource;
    Status:Integer;
begin
  Result:=nil;
  if not Assigned(Resolver) or (Path='') then Exit;
  Source.Data:=TSQLVariableTable.Create(True);
  try
    Status:=Resolver(User,PAnsiChar(UTF8String(Path)),@Source);
    if Source.Error<>'' then raise Exception.Create('@'+Path+': '+Source.Error);
    if (Status<>0) or (Source.Data.Items.Count=0) then Exit;
    Result:=Source.Data;
    Source.Data:=nil;
  finally
    Source.Data.Free;
  end;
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

initialization
  TParameterExpression.Registered.Add(TVersionExpression);
finalization
  TParameterExpression.Registered.Remove(TVersionExpression);
end.
