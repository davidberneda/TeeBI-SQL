{ Copyright 2026 by Steema Software }

unit TeeBISQL.API;

interface

uses {$IFDEF FPC}SysUtils,{$ELSE}System.SysUtils,{$ENDIF} BI.DataItem, BI.Expression, BI.SQL, BI.Arrays, BI.SQL.Script;

type
  TScalarCallback=procedure(Context,Args,Sink:Pointer); cdecl;
  TResolver=function(User:Pointer; Path:PAnsiChar; Sink:Pointer):Integer; cdecl;
  TSession=class(TSQLScript)
    Resolver,FunctionResolver:TResolver;
    FunctionUser:Pointer;
    User:Pointer;
    Error:UTF8String;
    function FindFunction(const Name:String):TParameterExpression; override;
    function ReadVariable(const Path:String):TDataItem; override;
    procedure Fail(const E:Exception);
  end;

procedure teebi_set_function_resolver(DB:TSession; Fn:TResolver; User:Pointer); cdecl;
function teebi_define_function(Sink:Pointer; Count:Integer; Types:PInteger;
  ReturnKind:Integer; Callback:TScalarCallback; Context:Pointer):Integer; cdecl;
procedure teebi_function_result(Sink,Data:Pointer; Error:PAnsiChar); cdecl;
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

uses BI.Expressions, {$IFDEF FPC}Variants{$ELSE}System.Variants{$ENDIF};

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

const Kinds:array[1..5] of TDataKind=(dkInt64,dkDouble,dkText,dkBoolean,dkDateTime);

type
  TScalarValue = record
    Number: Int64;
    RealValue: Double;
    Bytes: UTF8String;
    Flag: Byte;
    function Address(Kind: Integer): Pointer;
  end;

  TCallExpression = class;
  TArgument = record
    Expr: TExpression;
    Column: TDataItemExpression;
    Nested: TCallExpression;
    Kind: Integer;
    Storage: TScalarValue;
    ConstantValue: Boolean;
    function ReadComputed: Pointer;
    function ReadValue: Pointer;
  end;

  TCallExpression = class(TTypedParameterExpression)
  private
    Name, Error: string;
    Callback: TScalarCallback;
    Context: Pointer;
    ReturnKind: Integer;
    Signature: array of Integer;
    Args: array of TArgument;
    Pointers: array of Pointer;
    Answer: TScalarValue;
    Returned, IsNull: Boolean;
    function EvaluateCall: Pointer;
  protected
    function ResultClass: TExpressionClass; override;
    procedure SetExpression(const Value: TExpression); override;
  public
    procedure Assign(const Source: TExpression); override;
    function ColumnKind: TDataKind; override;
    function ToString: string; override;
    function Value: TData; override;
  end;

procedure teebi_set_function_resolver(DB:TSession; Fn:TResolver; User:Pointer); cdecl;
begin
  if DB=nil then Exit;
  DB.FunctionResolver:=Fn;
  DB.FunctionUser:=User;
end;

function teebi_define_function(Sink:Pointer; Count:Integer; Types:PInteger;
  ReturnKind:Integer; Callback:TScalarCallback; Context:Pointer):Integer; cdecl;
var C:TCallExpression;
    I:Integer;
begin
  Result:=-1;
  C:=TCallExpression(Sink);
  if C=nil then Exit;
  try
    if (Count<0) or ((Count>0) and (Types=nil)) or not Assigned(Callback) or
       (ReturnKind<Low(Kinds)) or (ReturnKind>High(Kinds)) then
      raise Exception.Create('Invalid function signature');
    SetLength(C.Signature,Count);
    for I:=0 to Count-1 do
    begin
      if (Types^<Low(Kinds)) or (Types^>High(Kinds)) then
        raise Exception.Create('Invalid argument type');
      C.Signature[I]:=Types^;
      Inc(Types);
    end;
    C.Context:=Context;
    C.ReturnKind:=ReturnKind;
    C.Callback:=Callback;
    Result:=0;
  except
    on E:Exception do C.Error:=E.Message;
  end;
end;

procedure teebi_function_result(Sink,Data:Pointer; Error:PAnsiChar); cdecl;
var C:TCallExpression;
begin
  C:=TCallExpression(Sink);
  if C=nil then Exit;
  try
    if Error<>nil then C.Error:=Input(Error)
    else
    begin
      C.IsNull:=Data=nil;
      if not C.IsNull then
        case C.ReturnKind of
          1: C.Answer.Number:=PInt64(Data)^;
          2,5: C.Answer.RealValue:=PDouble(Data)^;
          3: C.Answer.Bytes:=UTF8String(PAnsiChar(Data));
          4: C.Answer.Flag:=PByte(Data)^;
        end;
    end;
    C.Returned:=True;
  except
    on E:Exception do C.Error:=E.Message;
  end;
end;

function TSession.FindFunction(const Name:String):TParameterExpression;
var C:TCallExpression;
    Status:Integer;
begin
  if not Assigned(FunctionResolver) then Exit(nil);
  C:=TCallExpression.Create;
  try
    C.Name:='@'+Name;
    Status:=FunctionResolver(FunctionUser,PAnsiChar(UTF8String(Name)),C);
    if C.Error<>'' then raise ESQLParser.Create(C.Name+': '+C.Error);
    if (Status<>0) or not Assigned(C.Callback) then
      raise ESQLParser.Create('Unknown function: '+C.Name);
    Result:=C;
  except
    C.Free;
    raise;
  end;
end;

procedure TCallExpression.Assign(const Source:TExpression);
var C:TCallExpression;
begin
  C:=TCallExpression(Source);
  Name:=C.Name;
  Callback:=C.Callback;
  Context:=C.Context;
  ReturnKind:=C.ReturnKind;
  Signature:=C.Signature;
  inherited;
end;

function TCallExpression.ColumnKind:TDataKind;
begin
  Result:=Kinds[ReturnKind];
end;

function TCallExpression.ResultClass:TExpressionClass;
begin
  case ReturnKind of
    1: Result:=TIntegerExpression;
    2: Result:=TFloatExpression;
    3: Result:=TTextExpression;
    4: Result:=TBooleanExpression;
  else Result:=TDateTimeExpression;
  end;
end;

procedure TCallExpression.SetExpression(const Value:TExpression);
var I,N:Integer;
    E:TExpression;
    K:TDataKind;
begin
  inherited;
  if FParams=nil then N:=1 else N:=FParams.Count;
  if N<>Length(Signature) then
    raise ESQLParser.CreateFmt('%s expects %d arguments, got %d',[Name,Length(Signature),N]);
  SetLength(Args,N);
  SetLength(Pointers,N);
  for I:=0 to N-1 do
  begin
    if FParams=nil then E:=Value else E:=FParams[I];
    K:=TDataExpression.KindOf(E);
    if not (E is TNullExpression) and (K<>Kinds[Signature[I]]) and
       not ((Signature[I]=1) and (K=dkInt32)) and
       not ((Signature[I]=2) and (K in [dkInt32,dkInt64,dkSingle,dkExtended])) then
      raise ESQLParser.CreateFmt('%s: incompatible argument %d',[Name,I+1]);
    Args[I].Expr:=E;
    Args[I].Kind:=Signature[I];
    if E is TDataItemExpression then Args[I].Column:=TDataItemExpression(E)
    else if E is TCallExpression then Args[I].Nested:=TCallExpression(E)
    else if (E.ClassType=TIntegerExpression) or (E.ClassType=TFloatExpression) or
            (E.ClassType=TTextExpression) or (E.ClassType=TBooleanExpression) or
            (E.ClassType=TDateTimeExpression) or (E.ClassType=TNullExpression) then
    begin
      Pointers[I]:=Args[I].ReadValue;
      Args[I].ConstantValue:=True;
    end;
  end;
end;

function TScalarValue.Address(Kind:Integer):Pointer;
begin
  case Kind of
    1: Result:=@Number;
    3: Result:=PAnsiChar(Bytes);
    4: Result:=@Flag;
  else Result:=@RealValue;
  end;
end;

function TArgument.ReadComputed:Pointer;
var V:TData;
begin
  V:=Expr.Value;
  if VarIsNull(V) then Exit(nil);
  case Kind of
    1: Storage.Number:=V;
    2,5: Storage.RealValue:=V;
    3: Storage.Bytes:=UTF8String(string(V));
    4: Storage.Flag:=Ord(Boolean(V));
  end;
  Result:=Storage.Address(Kind);
end;

function TArgument.ReadValue:Pointer;
var D:TDataItem;
    Row:TInteger;
begin
  // Direct columns already have native storage. Computed expressions use
  // the existing evaluator and cross the ABI as typed values only.
  if Nested<>nil then
  begin
    Result:=Nested.EvaluateCall;
    if (Result<>nil) and (Kind=2) and (Nested.ReturnKind=1) then
    begin
      Storage.RealValue:=PInt64(Result)^;
      Result:=@Storage.RealValue;
    end;
    Exit;
  end;
  if Column<>nil then
  begin
    if Column.Hops=nil then Exit(nil);
    Row:=Column.Hops.Index;
    D:=Column.Data;
    if (Row<0) or D.Missing[Row] then Exit(nil);
    case D.Kind of
      dkInt32: Storage.Number:=D.Int32Data[Row];
      dkInt64: Storage.Number:=D.Int64Data[Row];
      dkSingle: Storage.RealValue:=D.SingleData[Row];
      dkDouble: Storage.RealValue:=D.DoubleData[Row];
      dkExtended: Storage.RealValue:=D.ExtendedData[Row];
      dkDateTime: Storage.RealValue:=D.DateTimeData[Row];
      dkText: Storage.Bytes:=UTF8String(D.TextData[Row]);
      dkBoolean: Storage.Flag:=Ord(D.BooleanData[Row]);
    end;
    if (Kind=2) and (D.Kind in [dkInt32,dkInt64]) then Storage.RealValue:=Storage.Number;
  end
  else Exit(ReadComputed);
  Result:=Storage.Address(Kind);
end;

function TCallExpression.ToString:string;
begin
  Result:=Name+'('+Expression.ToString+')';
end;

function TCallExpression.EvaluateCall:Pointer;
var I:Integer;
begin
  for I:=0 to High(Args) do
  begin
    if not Args[I].ConstantValue then Pointers[I]:=Args[I].ReadValue;
    if Pointers[I]=nil then Exit(nil);
  end;
  Returned:=False;
  Error:='';
  Callback(Context,Pointer(Pointers),Self);
  if Error<>'' then raise ESQLParser.Create(Name+': '+Error);
  if not Returned then raise ESQLParser.Create(Name+': missing return value');
  if IsNull then Result:=nil else Result:=Answer.Address(ReturnKind);
end;

// Only the surrounding TeeBI expression evaluator needs a TData result.
function TCallExpression.Value:TData;
begin
  if EvaluateCall=nil then Exit(TExpression.Null);
  case ReturnKind of
    1: Result:=Answer.Number;
    2: Result:=Answer.RealValue;
    3: Result:=Input(PAnsiChar(Answer.Bytes));
    4: Result:=Answer.Flag<>0;
    5: Result:=TDateTime(Answer.RealValue);
  else raise ESQLParser.Create(Name+': invalid return type');
  end;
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
