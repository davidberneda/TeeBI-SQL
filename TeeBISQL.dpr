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

uses {$IFDEF FPC}cthreads, cwstring,{$ENDIF} TeeBISQL.API;

exports teebi_open, teebi_import, teebi_query, teebi_query_format, teebi_export,
        teebi_error, teebi_free, teebi_close;

begin
  IsMultiThread:=True;
end.
