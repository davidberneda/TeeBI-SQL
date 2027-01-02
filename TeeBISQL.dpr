{ Copyright 2026 by Steema Software }

library TeeBISQL;

{$IFDEF TEEBI_VERIFY_RELEASE}
  {$IFNDEF RELEASE}{$MESSAGE ERROR 'RELEASE required'}{$ENDIF}
  {$IFOPT C+}{$MESSAGE ERROR 'Disable assertions'}{$ENDIF}
  {$IFOPT R+}{$MESSAGE ERROR 'Disable range checks'}{$ENDIF}
  {$IFOPT Q+}{$MESSAGE ERROR 'Disable overflow checks'}{$ENDIF}
  {$IFNDEF FPC}
    {$IFOPT O-}{$MESSAGE ERROR 'Enable optimization'}{$ENDIF}
    {$IFOPT D+}{$MESSAGE ERROR 'Disable debug information'}{$ENDIF}
    {$IFOPT L+}{$MESSAGE ERROR 'Disable local debug symbols'}{$ENDIF}
  {$ENDIF}
{$ENDIF}

{$IFDEF ANDROID}{$E so}{$ENDIF}

uses {$IF defined(FPC) and defined(UNIX)}cthreads, cwstring,{$ENDIF} TeeBISQL.API;

{$IFDEF ANDROID}
// RAD 13.2 emits a legacy .ctors entry that Android's loader does not run.
// The RTL needs the host's VM and application context before unit startup.
procedure StartLibrary; cdecl; external '' name 'teebi_start_rtl';

function teebi_android_init(VM,Context:Pointer):Integer; cdecl;
begin
  if (VM=nil) or (Context=nil) then Exit(-1);
  if System.JavaMachine=nil then
  begin
    System.JavaMachine:=VM;
    System.JavaContext:=Context;
    StartLibrary;
  end;
  Result:=0;
end;

exports teebi_android_init;
{$ENDIF}

exports teebi_set_function_resolver, teebi_define_function, teebi_function_result,
        teebi_version, teebi_set_resolver, teebi_column, teebi_list_column, teebi_source_error,
        teebi_open, teebi_import, teebi_query, teebi_query_format, teebi_export,
        teebi_error, teebi_free, teebi_close;

begin
  IsMultiThread:=True;
end.
