unit TeeBISQL.Client;

{$IFDEF FPC}{$mode delphiunicode}{$ENDIF}

interface

uses {$IFDEF FPC}Classes, Rtti, SysUtils, TypInfo, Generics.Collections{$ELSE}
  System.Classes, System.Rtti, System.SysUtils, System.TypInfo{$ENDIF};

type
  {$IFDEF FPC}
  TListAdapter = class
    class function Read(Instance: TObject): TValue; virtual; abstract;
  end;
  TListReader = class of TListAdapter;
  TTypedList<T> = class(TListAdapter)
    class function Read(Instance: TObject): TValue; override;
  end;
  {$ENDIF}
  TTeeBISQL = class(TComponent)
  private
    FDB: Pointer;
    FBindings: TStringList;
    FContext: TObject;
    procedure BindValue(const Name: string; const Value: TValue
                        {$IFDEF FPC}; Reader: TListReader = nil{$ENDIF});
    procedure Check(Success: Boolean);
  protected
    procedure Notification(AComponent: TComponent; Operation: TOperation); override;
  public
    constructor Create(Context: TObject = nil); reintroduce;
    procedure Bind(const Name: string; Value: TObject); overload;
    procedure Bind<T>(const Name: string; const Value: T); overload;
    {$IFDEF FPC}
    procedure BindList<T>(const Name: string; Items: TList<T>);
    {$ENDIF}
    procedure Unbind(const Name: string);
    destructor Destroy; override;
    procedure Import(const TableName, FileName: string);
    function Query(const SQL: string; const Format: string = 'json'): string;
    procedure ExportToFile(const SQL, FileName: string);
  end;

implementation

const
  {$IFDEF MSWINDOWS}
  Lib = 'TeeBISQL.dll';
  {$ELSE}
  {$IF Defined(MACOS) or Defined(DARWIN)}
  Lib = 'libTeeBISQL.dylib';
  {$ELSE}
  Lib = 'libTeeBISQL.so';
  {$ENDIF}
  {$ENDIF}

function teebi_open: Pointer; cdecl; external Lib;
procedure teebi_close(DB: Pointer); cdecl; external Lib;
function teebi_import(DB: Pointer; Name, Path: PAnsiChar): Integer; cdecl; external Lib;
function teebi_query_format(DB: Pointer; SQL, Format: PAnsiChar): PAnsiChar; cdecl; external Lib;
function teebi_export(DB: Pointer; SQL, Path: PAnsiChar): Integer; cdecl; external Lib;
function teebi_error(DB: Pointer): PAnsiChar; cdecl; external Lib;
procedure teebi_free(Data: Pointer); cdecl; external Lib;

type
  TBinding = class
    Value: TValue;
    Component: TComponent;
    Removed: Boolean;
    {$IFDEF FPC}Reader: TListReader;{$ENDIF}
  end;

  TResolve = function(User: Pointer; Path: PAnsiChar; Sink: Pointer): Integer; cdecl;

procedure teebi_set_resolver(DB: Pointer; Fn: TResolve; User: Pointer); cdecl; external Lib;
function teebi_list_column(Sink: Pointer; Name: PAnsiChar): Integer; cdecl; external Lib;
procedure teebi_source_error(Sink: Pointer; Msg: PAnsiChar); cdecl; external Lib;
function teebi_column(Sink: Pointer; Name: PAnsiChar; Kind, Count: Integer;
  Values, Missing: Pointer): Integer; cdecl; external Lib;

procedure Send(Sink: Pointer; const Name: string; Kind, N: Integer; Data: Pointer; Missing: Pointer = nil);
begin
  if teebi_column(Sink, PAnsiChar(UTF8String(Name)), Kind, N, Data, Missing) <> 0 then
    raise Exception.Create('Invalid column ' + Name);
end;

function ReadProperty(Prop: TRttiProperty; Instance: Pointer): TValue;
begin
  {$IFDEF FPC}
  // FPC 3.2.2 TRttiProperty.GetValue omits UnicodeString and WideString.
  case Prop.PropertyType.TypeKind of
    tkUString: Exit(TValue.From<UnicodeString>(GetUnicodeStrProp(TObject(Instance),PPropInfo(Prop.Handle))));
    tkWString: Exit(TValue.From<WideString>(GetWideStrProp(TObject(Instance),PPropInfo(Prop.Handle))));
  end;
  {$ENDIF}
  Result := Prop.GetValue(Instance);
end;

function Member(const Context: TRttiContext; Obj: TObject; const Name: string): TValue;
var T: TRttiType;
    P: TRttiProperty;
    Child: TComponent;
    {$IFNDEF FPC}F: TRttiField;{$ENDIF}
begin
  if Obj = nil then raise Exception.Create('Nil object before ' + Name);
  if Obj is TComponent then
  begin
    Child := TComponent(Obj).FindComponent(Name);
    if Child <> nil then Exit(TValue.From<TObject>(Child));
  end;
  T := Context.GetType(Obj.ClassType);
  P := T.GetProperty(Name);
  if (P <> nil) and P.IsReadable and (P.Visibility in [mvPublic, mvPublished]) then
    Exit(ReadProperty(P,Obj));
  {$IFNDEF FPC}
  F := T.GetField(Name);
  if (F <> nil) and (F.Visibility in [mvPublic, mvPublished]) then
    Exit(F.GetValue(Obj));
  {$ENDIF}
  raise Exception.Create('Unknown variable or property ' + Name);
end;

function TextBytes(const Value: UnicodeString): UTF8String;
begin
  if Pos(#0,Value) > 0 then raise Exception.Create('Embedded NUL');
  Result := UTF8String(Value);
end;

procedure WriteSource(Sink: Pointer; const Context: TRttiContext; const Source: TValue);
var Rows: array of TValue;
    N, I: Integer;
    Obj: TObject;
    T: TRttiType;
    P: TRttiProperty;
    {$IFNDEF FPC}
    F: TRttiField;
    Items: TRttiIndexedProperty;
    CountProp: TRttiProperty;
    {$ENDIF}

  procedure Column(const Name: string; Info: PTypeInfo; Prop: TRttiProperty
                   {$IFNDEF FPC}; Field: TRttiField{$ENDIF});
  var V: TValue;
      K, J: Integer;
      Instance, Data: Pointer;
      Numbers: array of Int64;
      Floats: array of Double;
      Flags, Missing: array of Byte;
      Strings: array of UTF8String;
      Text: array of PAnsiChar;
  begin
    case Info^.Kind of
      tkInteger, tkInt64: K := 1;
      tkFloat: if (Info = TypeInfo(TDateTime)) or (Info = TypeInfo(TDate)) or
                  (Info = TypeInfo(TTime)) then K := 5 else K := 2;
      tkString, tkLString, tkWString, tkUString{$IFDEF FPC}, tkAString{$ENDIF}: K := 3;
      {$IFDEF FPC}tkBool: K := 4;{$ENDIF}
      tkEnumeration: if Info = TypeInfo(Boolean) then K := 4 else K := 1;
    else
      raise Exception.Create('Unsupported column ' + Name + ': ' + string(Info^.Name));
    end;
    Data := nil;
    case K of
      1: begin SetLength(Numbers,N); Data := Pointer(Numbers); end;
      2,5: begin SetLength(Floats,N); Data := Pointer(Floats); end;
      3: begin SetLength(Strings,N); SetLength(Text,N); Data := Pointer(Text); end;
      4: begin SetLength(Flags,N); Data := Pointer(Flags); end;
    end;
    for J := 0 to N-1 do
    begin
      V := Rows[J];
      if (Prop <> nil) {$IFNDEF FPC}or (Field <> nil){$ENDIF} then
      begin
        if V.Kind = tkClass then Instance := Pointer(V.AsObject)
        else Instance := V.GetReferenceToRawData;
        if Instance = nil then
        begin
          if Missing = nil then SetLength(Missing,N);
          Missing[J] := 1;
          Continue;
        end;
        if Prop <> nil then V := ReadProperty(Prop,Instance)
        {$IFNDEF FPC}else V := Field.GetValue(Instance){$ENDIF};
      end;
      case K of
        1: Numbers[J] := V.AsOrdinal;
        2,5: Floats[J] := V.AsExtended;
        3: begin
             Strings[J] := TextBytes(V.{$IFDEF FPC}AsUnicodeString{$ELSE}AsString{$ENDIF});
             Text[J] := PAnsiChar(Strings[J]);
           end;
        4: Flags[J] := Ord(V.AsOrdinal <> 0);
      end;
    end;
    Send(Sink,Name,K,N,Data,Pointer(Missing));
  end;

  procedure Lines(List: TStrings);
  var J: Integer;
      Index: array of Int64;
      Strings: array of UTF8String;
      Text: array of PAnsiChar;
  begin
    N := List.Count;
    SetLength(Index,N);
    SetLength(Strings,N);
    SetLength(Text,N);
    for J := 0 to N-1 do
    begin
      Index[J] := J+1;
      Strings[J] := TextBytes(List[J]);
      Text[J] := PAnsiChar(Strings[J]);
    end;
    Send(Sink,'LineNo',1,N,Pointer(Index));
    Send(Sink,'Text',3,N,Pointer(Text));
    if teebi_list_column(Sink,'Text') <> 0 then raise Exception.Create('Invalid list column');
  end;

begin
  T := nil;
  if Source.Kind in [tkArray,tkDynArray] then
  begin
    N := Source.GetArrayLength;
    SetLength(Rows,N);
    for I := 0 to N-1 do Rows[I] := Source.GetArrayElement(I);
    {$IFNDEF FPC}
    if Source.Kind = tkDynArray then
      T := TRttiDynamicArrayType(Context.GetType(Source.TypeInfo)).ElementType
    else T := TRttiArrayType(Context.GetType(Source.TypeInfo)).ElementType;
    {$ELSE}
    if Source.Kind = tkDynArray then T := Context.GetType(GetTypeData(Source.TypeInfo)^.ElType2);
    {$ENDIF}
  end
  else if Source.Kind = tkClass then
  begin
    Obj := Source.AsObject;
    if Obj = nil then raise Exception.Create('Nil source');
    if Obj is TStrings then
    begin
      Lines(TStrings(Obj));
      Exit;
    end;
    T := Context.GetType(Obj.ClassType);
    {$IFNDEF FPC}
    Items := T.GetIndexedProperty('Items');
    CountProp := T.GetProperty('Count');
    if (Items <> nil) and Items.IsReadable and (Items.Visibility in [mvPublic,mvPublished])
       and (CountProp <> nil) and CountProp.IsReadable and
       (CountProp.Visibility in [mvPublic,mvPublished]) then
    begin
      N := CountProp.GetValue(Obj).AsOrdinal;
      SetLength(Rows,N);
      for I := 0 to N-1 do Rows[I] := Items.GetValue(Obj,[I]);
      T := Items.PropertyType;
    end
    else
    {$ENDIF}
    begin
      N := 1;
      SetLength(Rows,N);
      Rows[0] := Source;
    end;
  end
  else
  begin
    N := 1;
    SetLength(Rows,N);
    Rows[0] := Source;
  end;
  if (T = nil) and (N > 0) then T := Context.GetType(Rows[0].TypeInfo);
  if T = nil then raise Exception.Create('Missing element RTTI');
  if T.TypeKind in [tkRecord,tkClass] then
  begin
    {$IFNDEF FPC}
    for F in T.GetFields do
      if F.Visibility in [mvPublic,mvPublished] then
        Column(F.Name,F.FieldType.Handle,nil,F);
    {$ENDIF}
    for P in T.GetProperties do
      if P.IsReadable and (P.Visibility in [mvPublic,mvPublished]) then
        Column(P.Name,P.PropertyType.Handle,P{$IFNDEF FPC},nil{$ENDIF});
  end
  else Column('Value',T.Handle,nil{$IFNDEF FPC},nil{$ENDIF});
end;

function Resolve(User: Pointer; Path: PAnsiChar; Sink: Pointer): Integer; cdecl;
var Client: TTeeBISQL;
    S, Name: string;
    I: Integer;
    B: TBinding;
    First: Boolean;
    V: TValue;
    Context: TRttiContext;
begin
  Result := -1;
  try
    Client := TTeeBISQL(User);
    S := UTF8ToString(Path) + '.';
    Context := TRttiContext.Create;
    try
      V := TValue.From<TObject>(Client.FContext);
      First := True;
      while S <> '' do
      begin
        I := Pos('.',S);
        Name := Copy(S,1,I-1);
        if Name = '' then raise Exception.Create('Empty variable name');
        if First then I := Client.FBindings.IndexOf(Name)
        else I := -1;
        First := False;
        Delete(S,1,Length(Name)+1);
        if I >= 0 then
        begin
          B := TBinding(Client.FBindings.Objects[I]);
          if B.Removed then raise Exception.Create('Component destroyed');
          V := B.Value;
          {$IFDEF FPC}
          if Assigned(B.Reader) then V := B.Reader.Read(V.AsObject);
          {$ENDIF}
        end
        else
        begin
          if V.AsObject = nil then Exit;
          V := Member(Context,V.AsObject,Name);
        end;
      end;
      WriteSource(Sink,Context,V);
      Result := 0;
    finally
      Context.Free;
    end;
  except
    on E: Exception do teebi_source_error(Sink,PAnsiChar(UTF8String(E.Message)));
  end;
end;

procedure TTeeBISQL.Notification(AComponent: TComponent; Operation: TOperation);
var I: Integer;
    B: TBinding;
begin
  inherited;
  if Operation <> opRemove then Exit;
  if FContext = AComponent then FContext := nil;
  if FBindings <> nil then
    for I := 0 to FBindings.Count-1 do
    begin
      B := TBinding(FBindings.Objects[I]);
      if B.Component = AComponent then
      begin
        B.Removed := True;
        B.Component := nil;
        B.Value := TValue.Empty;
      end;
    end;
end;

procedure TTeeBISQL.Unbind(const Name: string);
var I: Integer;
begin
  I := FBindings.IndexOf(Name);
  if I >= 0 then FBindings.Delete(I);
end;

procedure TTeeBISQL.Bind(const Name: string; Value: TObject);
begin
  BindValue(Name,TValue.From<TObject>(Value));
end;

procedure TTeeBISQL.Bind<T>(const Name: string; const Value: T);
begin
  BindValue(Name,TValue.From<T>(Value));
end;

{$IFDEF FPC}
// FPC 3.2 has no indexed property RTTI. Keep the concrete element type.
class function TTypedList<T>.Read(Instance: TObject): TValue;
var Values: TArray<T>;
begin
  if Instance = nil then raise Exception.Create('Nil list');
  Values := TList<T>(Instance).ToArray;
  TValue.Make(@Values,TypeInfo(TArray<T>),Result);
end;

procedure TTeeBISQL.BindList<T>(const Name: string; Items: TList<T>);
begin
  BindValue(Name,TValue.From<TObject>(Items),TTypedList<T>);
end;
{$ENDIF}

procedure TTeeBISQL.BindValue(const Name: string; const Value: TValue
                              {$IFDEF FPC}; Reader: TListReader{$ENDIF});
var B: TBinding;
begin
  if (Name = '') or (Pos('.',Name) > 0) or (Name[1] = '@') then
    raise Exception.Create('Expected a root variable name');
  B := TBinding.Create;
  try
    B.Value := Value;
    {$IFDEF FPC}B.Reader := Reader;{$ENDIF}
    if (Value.Kind = tkClass) and (Value.AsObject is TComponent) then
    begin
      B.Component := TComponent(Value.AsObject);
      B.Component.FreeNotification(Self);
    end;
    Unbind(Name);
    FBindings.AddObject(Name,B);
  except
    B.Free;
    raise;
  end;
end;

constructor TTeeBISQL.Create(Context: TObject);
begin
  inherited Create(nil);
  FBindings := TStringList.Create;
  FBindings.OwnsObjects := True;
  FContext := Context;
  if Context is TComponent then TComponent(Context).FreeNotification(Self);
  FDB := teebi_open;
  if FDB = nil then raise Exception.Create('Cannot open TeeBI-SQL');
  teebi_set_resolver(FDB,Resolve,Self);
end;

destructor TTeeBISQL.Destroy;
begin
  teebi_close(FDB);
  FreeAndNil(FBindings);
  inherited;
end;

procedure TTeeBISQL.Check(Success: Boolean);
begin
  if not Success then
    raise Exception.Create(UTF8ToString(teebi_error(FDB)));
end;

procedure TTeeBISQL.Import(const TableName, FileName: string);
begin
  Check(teebi_import(FDB, PAnsiChar(UTF8String(TableName)), PAnsiChar(UTF8String(FileName))) = 0);
end;

function TTeeBISQL.Query(const SQL, Format: string): string;
var P: PAnsiChar;
begin
  P := teebi_query_format(FDB, PAnsiChar(UTF8String(SQL)), PAnsiChar(UTF8String(Format)));
  Check(P <> nil);
  try
    Result := UTF8ToString(P);
  finally
    teebi_free(P);
  end;
end;

procedure TTeeBISQL.ExportToFile(const SQL, FileName: string);
begin
  Check(teebi_export(FDB, PAnsiChar(UTF8String(SQL)), PAnsiChar(UTF8String(FileName))) = 0);
end;

end.
