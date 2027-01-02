program RowChecks;
{$APPTYPE CONSOLE}
uses SysUtils, BI.Arrays, BI.DataItem;

procedure CheckRange(const First,Last:Int64);
var Index:TRowIndex;
    Col:TDataItem;
begin
  Col:=TDataItem.Create(dkInt64);
  try
    Col.Resize(3);
    Col.Int64Data[0]:=Last;
    Col.Int64Data[1]:=First;
    Col.Int64Data[2]:=Last;
    Index.Init(Col);
    if Index.Add(2)<>-1 then Halt(6);
    if Index.Add(1)<>-1 then Halt(7);
    if Index.Add(0)<>2 then Halt(8);
    Index.Finish;
    if Index.FindInteger(First)<>1 then Halt(9);
    if Index.FindInteger(Last)<>0 then Halt(10);
    if Index.FindInteger(First+1)<>-1 then Halt(11);
    if (First>Low(Int64)) and (Index.FindInteger(Low(Int64))<>-1) then Halt(12);
    if (Last<High(Int64)) and (Index.FindInteger(High(Int64))<>-1) then Halt(13);
  finally
    Col.Free;
  end;
end;

procedure CheckText;
var Index:TRowIndex;
    Col:TDataItem;
    I:TInteger;
begin
  Col:=TDataItem.Create(dkText);
  try
    Col.Resize(1024);
    Col.TextData[0]:='';
    Col.TextData[1]:='a'#0'b';
    Col.TextData[2]:='a'#0'c';
    Col.TextData[3]:='A';
    Col.TextData[4]:='a';
    Col.TextData[5]:=Col.TextData[1];
    for I:=6 to Col.Count-1 do
        Col.TextData[I]:='prefix'+IntToStr(I);
    Index.Init(Col);
    for I:=0 to Col.Count-1 do
        if I=5 then
        begin
          if Index.Add(I)<>1 then Halt(14);
        end
        else if Index.Add(I)<>-1 then Halt(15);
    Index.Finish;
    for I:=0 to Col.Count-1 do
        if (I<>1) and (Index.FindText(Col.TextData[I])<>I) then Halt(16);
    if Index.FindText('a'#0'd')<>-1 then Halt(17);
    Index.Clear;
  finally
    Col.Free;
  end;
end;

var Idx:TRowIndex;
    Col:TDataItem;
    I:TInteger;
    K:TDataKind;
    X:Int64;
    V:String;
begin
  CheckText;
  CheckRange(Low(Int64),Low(Int64)+3);
  CheckRange(High(Int64)-3,High(Int64));
  CheckRange(Low(Int64),High(Int64));
  CheckRange(-1,1);
  for K in [dkInt32,dkInt64,dkText] do
  begin
    Col:=TDataItem.Create(K);
    try
      Col.Resize(20000);
      for I:=0 to 19999 do
      begin
        X:=I-10000;
        case K of
          dkInt32: Col.Int32Data[I]:=X;
          dkInt64: Col.Int64Data[I]:=X*4294967296+17;
          dkText: Col.TextData[I]:='test'+IntToStr(X);
        end;
      end;
      Idx.Init(Col);
      for I:=0 to 19999 do
          if Idx.Add(I)<>-1 then Halt(1);
      for I:=19999 downto 0 do
      begin
        X:=I-10000;
        case K of
          dkInt32: if Idx.FindInteger(X)<>I then Halt(2);
          dkInt64: if Idx.FindInteger(X*4294967296+17)<>I then Halt(3);
          dkText: begin
            V:='test'+IntToStr(X);
            if Idx.FindText(V)<>I then Halt(4);
          end;
        end;
        if Idx.Add(I)<>I then Halt(5);
      end;
      Idx.Clear;
    finally
      Col.Free;
    end;
  end;
  WriteLn('Row checks passed');
end.
