program SQLFunctions;
{$IFDEF FPC}{$mode delphiunicode}{$ELSE}{$APPTYPE CONSOLE}{$ENDIF}

uses {$IFDEF FPC}{$IFDEF UNIX}cwstring,{$ENDIF}Classes, SysUtils,{$ELSE}
     System.Classes, System.SysUtils,{$ENDIF} TeeBISQL.Client;

type
  TPrices = array of Integer;
  TShop = class(TComponent, ISQLFunctions)
  private
    TaxRate: Double;
    function WithTax(const Args: array of TSQLValue): TSQLValue;
  public
    procedure RegisterSQL(SQL: TTeeBISQL);
    procedure Report;
  end;

function TShop.WithTax(const Args: array of TSQLValue): TSQLValue;
begin
  Result := TSQLValue.FromDouble(Args[0].RealValue * (1 + TaxRate));
end;

procedure TShop.RegisterSQL(SQL: TTeeBISQL);
begin
  SQL.Bind('WithTax', [sqlDouble], sqlDouble, WithTax);
end;

function Eligible(const Args: array of TSQLValue): TSQLValue;
begin
  Result := TSQLValue.FromBoolean(Args[0].Number >= Args[1].Number);
end;

procedure TShop.Report;
var SQL: TTeeBISQL;
    Prices: TPrices;
begin
  TaxRate := 0.20;
  SQL := TTeeBISQL.Create(Self);
  try
    SetLength(Prices,3);
    Prices[0] := 5;
    Prices[1] := 10;
    Prices[2] := 20;
    SQL.Bind<TPrices>('Prices',Prices);
    SQL.Bind<Integer>('Minimum',10);
    SQL.Bind('Eligible', [sqlInt64,sqlInt64], sqlBoolean, Eligible);
    Writeln(SQL.Query('SELECT Value, @WithTax(Value) AS Total FROM @Prices ' +
                      'WHERE @Eligible(Value, @Minimum)', 'csv'));
  finally
    SQL.Free;
  end;
end;

var Shop: TShop;
begin
  Shop := TShop.Create(nil);
  try
    Shop.Report;
  finally
    Shop.Free;
  end;
end.
