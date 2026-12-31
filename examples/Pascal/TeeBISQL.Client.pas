unit TeeBISQL.Client;

{$IFDEF FPC}{$mode delphiunicode}{$ENDIF}

interface

type
  TTeeBISQL = class
  private
    FDB: Pointer;
    procedure Check(Success: Boolean);
  public
    constructor Create;
    destructor Destroy; override;
    procedure Import(const TableName, FileName: string);
    function Query(const SQL: string; const Format: string = 'json'): string;
    procedure ExportToFile(const SQL, FileName: string);
  end;

implementation

uses {$IFDEF FPC}SysUtils{$ELSE}System.SysUtils{$ENDIF};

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

constructor TTeeBISQL.Create;
begin
  inherited;
  FDB := teebi_open;
  if FDB = nil then raise Exception.Create('Cannot open TeeBI-SQL');
end;

destructor TTeeBISQL.Destroy;
begin
  teebi_close(FDB);
  inherited;
end;

procedure TTeeBISQL.Check(Success: Boolean);
begin
  if not Success then
    raise Exception.Create({$IFDEF FPC}AnsiString{$ELSE}UTF8ToString{$ENDIF}(teebi_error(FDB)));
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
