{ Copyright 2026 by Steema Software }

library TeeBISQL;

{$IFDEF ANDROID}{$E so}{$ENDIF}

uses TeeBISQL.API;

exports teebi_open, teebi_import, teebi_query, teebi_query_format, teebi_export,
        teebi_error, teebi_free, teebi_close;

begin
  IsMultiThread:=True;
end.
