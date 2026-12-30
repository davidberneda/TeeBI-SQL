program Sales;
{$APPTYPE CONSOLE}

uses System.SysUtils;

const Lib = 'TeeBISQL.dll';
function teebi_open: Pointer; cdecl; external Lib;
function teebi_query(DB: Pointer; SQL: PAnsiChar): PAnsiChar; cdecl; external Lib;
function teebi_error(DB: Pointer): PAnsiChar; cdecl; external Lib;
procedure teebi_free(Data: Pointer); cdecl; external Lib;
procedure teebi_close(DB: Pointer); cdecl; external Lib;

var DB: Pointer;
    Data: PAnsiChar;
    SQL: UTF8String;
begin
  DB := teebi_open;
  if DB = nil then Halt(1);
  try
    SQL := 'SELECT SUM(Amount) AS total FROM ''sales.csv''';
    Data := teebi_query(DB, PAnsiChar(SQL));
    if Data = nil then raise Exception.Create(UTF8ToString(teebi_error(DB)));
    try
      Writeln(UTF8ToString(Data));
    finally
      teebi_free(Data);
    end;
  finally
    teebi_close(DB);
  end;
end.
