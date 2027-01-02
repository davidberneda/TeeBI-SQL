program HopChecks;
{$APPTYPE CONSOLE}

uses SysUtils, Diagnostics, BI.Arrays, BI.DataItem, BI.Expressions;

procedure Check(OK:Boolean);
begin
  if not OK then raise Exception.Create('Unexpected route index');
end;

var Lines,Orders,Customers,CustomerID,OwnerID,OrderID,LineOrder:TDataItem;
    Routes:TDataHops;
    Row,Order,Customer,I,Mode:Integer;
    Timer:TStopwatch;
    Total:Int64;
begin
  Lines:=TDataItem.Create(True);
  Orders:=TDataItem.Create(True);
  Customers:=TDataItem.Create(True);
  Routes:=TDataHops.Create;
  try
    CustomerID:=Customers.Items.Add('ID',dkInt32);
    OrderID:=Orders.Items.Add('ID',dkInt32);
    OwnerID:=Orders.Items.Add('Customer',dkInt32);
    LineOrder:=Lines.Items.Add('OrderID',dkInt32);
    Customers.Resize(2);
    Orders.Resize(2);
    Lines.Resize(3);
    CustomerID.Int32Data[0]:=10;
    CustomerID.Int32Data[1]:=20;
    OrderID.Int32Data[0]:=1;
    OrderID.Int32Data[1]:=2;
    OwnerID.Int32Data[0]:=20;
    OwnerID.Int32Data[1]:=10;
    LineOrder.Int32Data[0]:=2;
    LineOrder.Int32Data[1]:=1;
    LineOrder.Int32Data[2]:=3;
    OwnerID.Master:=CustomerID;
    LineOrder.Master:=OrderID;

    Routes.Main:=Lines;
    Row:=Routes.Add(Lines);
    Order:=Routes.Add(Orders);
    Customer:=Routes.Add(Customers);
    Routes.Init;
    Check(Routes.Valid);
    Routes.Invalidate(1);
    Check(Routes.Hops[Customer].Index=1);
    Check(Routes.Hops[Order].Index=0);
    Routes.Invalidate(2);
    Check(Routes.Hops[Order].Index=-1);
    Check(Routes.Hops[Customer].Index=-1);
    Routes.Invalidate(0);
    Check(Routes.Hops[Row].Index=0);
    Check(Routes.Hops[Customer].Index=0);
    Check(Routes.Hops[Order].Index=1);

    // Compare reading a route occasionally with reading every route every row.
    for Mode:=0 to 1 do
    begin
      Total:=0;
      Timer:=TStopwatch.StartNew;
      for I:=0 to 19999999 do
      begin
        Routes.Invalidate(I and 1);
        Inc(Total,Routes.Hops[Row].Index);
        if (Mode=1) or ((I mod 10)=1) then
        begin
          Inc(Total,Routes.Hops[Customer].Index);
          Inc(Total,Routes.Hops[Order].Index);
        end;
      end;
      Timer.Stop;
      Check(Total=12000000+18000000*Mode);
      WriteLn('Mode ',Mode,' ms ',Timer.ElapsedMilliseconds);
    end;
  finally
    Routes.Free;
    Lines.Free;
    Orders.Free;
    Customers.Free;
  end;
end.

