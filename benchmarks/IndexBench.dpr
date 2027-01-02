program IndexBench;
{$APPTYPE CONSOLE}
{$IFOPT C+}{$MESSAGE ERROR 'Disable assertions'}{$ENDIF}
uses Windows, SysUtils, Diagnostics, Generics.Collections;

type
  TEngine=record
    Lib:HMODULE;
    DB:Pointer;
    Open:function:Pointer; cdecl;
    Load:function(D:Pointer; Name,Path:PAnsiChar):Integer; cdecl;
    Query:function(D:Pointer; SQL:PAnsiChar):PAnsiChar; cdecl;
    Error:function(D:Pointer):PAnsiChar; cdecl;
    Release,Close:procedure(P:Pointer); cdecl;
    procedure Init(const Path:string);
    function Run(const SQL:UTF8String):UTF8String;
    procedure Done;
  end;

procedure TEngine.Init(const Path:string);
  procedure Import(const Name,FileName:UTF8String);
  begin
    if Load(DB,PAnsiChar(Name),PAnsiChar(FileName))<>0 then
       raise Exception.Create(string(Error(DB)));
  end;
begin
  Lib:=LoadLibrary(PChar(ExpandFileName(Path)));
  if Lib=0 then RaiseLastOSError;
  @Open:=GetProcAddress(Lib,'teebi_open');
  @Load:=GetProcAddress(Lib,'teebi_import');
  @Query:=GetProcAddress(Lib,'teebi_query');
  @Error:=GetProcAddress(Lib,'teebi_error');
  @Release:=GetProcAddress(Lib,'teebi_free');
  @Close:=GetProcAddress(Lib,'teebi_close');
  DB:=Open();
  if DB=nil then raise Exception.Create('Cannot open database');
  Import('facts',UTF8String('build/measure/'+ParamStr(5)+'facts.csv'));
  Import('dim',UTF8String('build/measure/'+ParamStr(5)+'dim.csv'));
end;

function TEngine.Run(const SQL:UTF8String):UTF8String;
var P:PAnsiChar;
begin
  P:=Query(DB,PAnsiChar(SQL));
  if P=nil then raise Exception.Create(string(Error(DB)));
  try Result:=UTF8String(P); finally Release(P); end;
end;

procedure TEngine.Done;
begin
  if DB<>nil then Close(DB);
  if Lib<>0 then FreeLibrary(Lib);
end;

var E:array[0..1] of TEngine;
    Duration:Integer;

procedure Measure(const Name,SQL:UTF8String);
var Reference,Actual:UTF8String;
    Samples:array[0..1] of TList<Double>;
    RoundNo,Part,J:Integer;
    Clock:TStopwatch;
    Start,Elapsed:Int64;
    Median:array[0..1] of Double;
begin
  Reference:=E[0].Run(SQL);
  if Reference<>E[1].Run(SQL) then raise Exception.Create('Mismatch '+string(Name));
  for J:=0 to 1 do Samples[J]:=TList<Double>.Create;
  try
    for RoundNo:=0 to 3 do
      for Part:=0 to 1 do
      begin
        J:=(RoundNo+Part) mod 2;
        Clock:=TStopwatch.StartNew;
        repeat
          Start:=TStopwatch.GetTimeStamp;
          Actual:=E[J].Run(SQL);
          Elapsed:=TStopwatch.GetTimeStamp-Start;
          if Actual<>Reference then raise Exception.Create('Mismatch '+string(Name));
          Samples[J].Add(1000.0*Elapsed/TStopwatch.Frequency);
        until Clock.ElapsedMilliseconds>=Duration;
      end;
    for J:=0 to 1 do
    begin
      Samples[J].Sort;
      Median[J]:=(Samples[J][Samples[J].Count div 2]+Samples[J][(Samples[J].Count-1) div 2])/2;
    end;
    WriteLn(Name,' ',Median[0]:0:3,' ',Median[1]:0:3,' ',Samples[0].Count,' ',Samples[1].Count);
    Flush(Output);
  finally
    for J:=0 to 1 do Samples[J].Free;
  end;
end;

procedure Key(const K:UTF8String);
begin
  Measure('join_'+K,'select d.zone,sum(f.amount) as total from facts f join dim d on f.'+K+'=d.'+K+' group by d.zone order by d.zone');
  Measure('group_'+K,'select '+K+',sum(amount) as total from facts group by '+K+' order by '+K);
end;

begin
  if not (ParamCount in [4,5]) then raise Exception.Create('Usage: IndexBench before.dll after.dll milliseconds logical_cpu [dataset]');
  Duration:=StrToInt(ParamStr(3));
  if SetThreadAffinityMask(GetCurrentThread,NativeUInt(1) shl StrToInt(ParamStr(4)))=0 then
     RaiseLastOSError;
  try
    E[0].Init(ParamStr(1));
    E[1].Init(ParamStr(2));
    if ParamCount=5 then
    begin
      Measure('join_'+UTF8String(ParamStr(5)),'select d.zone,sum(f.amount) as total from facts f join dim d on f.labelkey=d.code group by d.zone order by d.zone');
      Measure('group_'+UTF8String(ParamStr(5)),'select labelkey,sum(amount) as total from facts group by labelkey order by labelkey');
    end
    else
    begin
      if E[0].Run('select wide,bigkey from dim limit 1')<>E[1].Run('select wide,bigkey from dim limit 1') then
         raise Exception.Create('Int64 import mismatch');
      Key('sparse');
      Key('wide');
      Key('labelkey');
      Key('dense');
      Key('bigkey');
      Measure('multi','select category,area,sum(amount) as total from facts group by category,area order by category,area');
      Measure('filter','select sum(amount) as total from facts where amount>=950');
    end;
  finally
    E[1].Done;
    E[0].Done;
  end;
end.
