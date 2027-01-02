program FastCSVBench;
{$APPTYPE CONSOLE}

uses SysUtils, System.IOUtils, Diagnostics, BI.Arrays, BI.DataItem, BI.CSV, BI.CSV.Fast, BI.SQL;

procedure Check(OK:Boolean; const Msg:String);
begin
  if not OK then raise Exception.Create(Msg);
end;

procedure Compare(A,B:TDataItem);
var I,J:Integer;
    X,Y:TDataItem;
begin
  Check(A.Count=B.Count,'Row count');
  Check(A.Items.Count=B.Items.Count,'Column count');
  for I:=0 to A.Items.Count-1 do
  begin
    X:=A.Items[I];
    Y:=B.Items[I];
    Check((X.Name=Y.Name) and (X.Kind=Y.Kind) and (X.Count=Y.Count),'Schema');
    for J:=0 to X.Count-1 do
    begin
      if X.Missing[J]<>Y.Missing[J] then
         raise Exception.CreateFmt('Missing flag at %d,%d',[I,J]);
      if X.Missing[J] then Continue;
      case X.Kind of
        dkText: if X.TextData[J]=Y.TextData[J] then Continue;
        dkInt32: if X.Int32Data[J]=Y.Int32Data[J] then Continue;
      else if X.DataToString(J)=Y.DataToString(J) then Continue;
      end;
      raise Exception.CreateFmt('Mismatch at %d,%d',[I,J]);
    end;
  end;
end;

procedure CheckInputs;
var Path:String;
  procedure Test(const Text:String; Expected:Boolean);
  var A,B:TDataItem;
      Mode:TCSVReaderMode;
  begin
    TFile.WriteAllText(Path,Text,TEncoding.ASCII);
    A:=TBICSV.FromFile(Path);
    try
      Check(TBIFastCSV.TryFromFile(Path,B)=Expected,'Unexpected path for '+Text);
      if not Expected then
      begin
        Check(B=nil,'Partial output on fallback');
        B:=TBIFastCSV.FromFile(Path);
      end;
      try
        Compare(A,B);
      finally
        B.Free;
      end;
      for Mode:=Low(TCSVReaderMode) to High(TCSVReaderMode) do
      begin
        TSQLParser.CSVReaderMode:=Mode;
        try
          B:=TSQLParser.ReadTable(Path);
        except
          on E:ESQLParser do
          begin
            if (Mode=TCSVReaderMode.Fast) and not Expected and
               (Pos('Unsupported fast CSV format',E.Message)=1) then Continue;
            raise;
          end;
        end;
        try
          Check(Expected or (Mode<>TCSVReaderMode.Fast),'Fast did not reject');
          Compare(A,B);
        finally
          B.Free;
        end;
      end;
    finally
      TSQLParser.CSVReaderMode:=TCSVReaderMode.Classic;
      A.Free;
    end;
  end;
const Header='region,amount'#10'R10,256'#10;
begin
  Check(TSQLParser.CSVReaderMode=TCSVReaderMode.Classic,'Default mode');
  Path:=TPath.Combine(TPath.GetTempPath,TPath.GetRandomFileName+'.csv');
  try
    Test(Header+'Q11,432'#10'R10,23'#10,True);
    Test(Header+'LongName,42',True);
    Test('id,n'#10'A,12'#10'B,34',True);
    Test('id,n'#10'AB,12'#10'CD,34',True);
    Test(Header+'R11,-999999999',True);
    Test('code,n,qty'#13#10'ABC,32,55'#13#10'XBC,64,-12'#13#10'ABC,77,88'#13#10,True);
    Test(Header+'R11,12345678901',False);
    Test(Header+'R11,',False);
    Test(Header+'"R,11",77',False);
    Test(Header+'R11,12.25',False);
    Test(Header+'R11,other',False);
  finally
    TFile.Delete(Path);
  end;
end;

procedure Run;
var Path:String;
    Reference,Table:TDataItem;
    Clock:TStopwatch;
    I,J:Integer;
    Fast:Boolean;
    MS:Double;
begin
  CheckInputs;
  Path:=ExpandFileName(ParamStr(1));
  Reference:=TBICSV.FromFile(Path);
  try
    Writeln('rows=',Reference.Count,' columns=',Reference.Items.Count);
    Check(TBIFastCSV.TryFromFile(Path,Table),'Fast path rejected input');
    try
      Compare(Reference,Table);
    finally
      Table.Free;
    end;
    Writeln('pair,fast,ms');
    for I:=1 to 12 do
      for J:=0 to 1 do
      begin
        Fast:=Odd(I+J);
        Clock:=TStopwatch.StartNew;
        if Fast then
          Check(TBIFastCSV.TryFromFile(Path,Table),'Fast path rejected input')
        else Table:=TBICSV.FromFile(Path);
        MS:=Clock.ElapsedTicks*1000.0/TStopwatch.Frequency;
        try
          Compare(Reference,Table);
          Writeln(I,',',Ord(Fast),',',MS:0:4);
        finally
          Table.Free;
        end;
      end;
  finally
    Reference.Free;
  end;
end;

begin
  try
    Run;
  except
    on E:Exception do
    begin
      Writeln(E.Message);
      ExitCode:=1;
    end;
  end;
end.
