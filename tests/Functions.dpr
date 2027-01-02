program Functions;
{$IFDEF FPC}{$mode delphiunicode}{$ELSE}{$APPTYPE CONSOLE}{$ENDIF}
uses {$IFDEF FPC}Classes, SysUtils,{$ELSE}System.Classes, System.SysUtils,{$ENDIF}
     TeeBISQL.Client;

type
  TContext = class(TComponent, ISQLFunctions)
  public
    Factor, Calls: Integer;
    procedure RegisterSQL(SQL: TTeeBISQL);
    function Scale(const Args: array of TSQLValue): TSQLValue;
  end;

procedure TContext.RegisterSQL(SQL: TTeeBISQL);
begin
  SQL.Bind('Scale',[sqlInt64],sqlInt64,Scale);
end;

function TContext.Scale(const Args: array of TSQLValue): TSQLValue;
begin
  Inc(Calls);
  Result := TSQLValue.FromInt(Args[0].Number * Factor);
end;

function AddOne(const Args: array of TSQLValue): TSQLValue;
begin
  Result := TSQLValue.FromInt(Args[0].Number+1);
end;

function Cost(const Args: array of TSQLValue): TSQLValue;
begin
  Result := TSQLValue.FromDouble(Args[0].RealValue * Args[1].RealValue);
end;

function Valid(const Args: array of TSQLValue): TSQLValue;
begin
  Result := TSQLValue.FromBoolean(Pos('@',Args[0].Text)>0);
end;

function LabelOf(const Args: array of TSQLValue): TSQLValue;
begin
  Result := TSQLValue.FromText(Args[0].Text+':'+IntToStr(Args[1].Number));
end;

function Today(const Args: array of TSQLValue): TSQLValue;
begin
  Result := TSQLValue.FromDate(EncodeDate(2026,1,1));
end;

function Echo(const Args: array of TSQLValue): TSQLValue;
begin
  Result := Args[0];
end;

function Absent(const Args: array of TSQLValue): TSQLValue;
begin
  Result := TSQLValue.Null;
end;

function Fail(const Args: array of TSQLValue): TSQLValue;
begin
  raise Exception.Create('domain error');
end;

procedure Check(SQL: TTeeBISQL; const Query, Expected: string);
var S: string;
begin
  try
    S := SQL.Query(Query);
  except
    on E:Exception do raise Exception.Create(Query+' failed: '+E.Message);
  end;
  if Pos('"rows":'+Expected+'}',S)=0 then raise Exception.Create(Query+' returned '+S);
end;

procedure Reject(SQL: TTeeBISQL; const Query, Expected: string);
begin
  try
    SQL.Query(Query);
  except
    on E: Exception do
      if Pos(LowerCase(Expected),LowerCase(E.Message))>0 then Exit else raise;
  end;
  raise Exception.Create('Unexpected success: '+Query);
end;

procedure Run;
var C: TContext;
    SQL, Other: TTeeBISQL;
    Names: TStringList;
begin
  C := TContext.Create(nil);
  C.Factor := 3;
  SQL := TTeeBISQL.Create(C);
  Other := TTeeBISQL.Create;
  Names := TStringList.Create;
  try
    Check(SQL,'select @scale(4) as N','[[12]]');
    C.Factor := 4;
    Check(SQL,'select @Scale(4)','[[16]]');
    Reject(Other,'select @Scale(4)','@Scale');
    SQL.Bind('scale',[sqlInt64],sqlInt64,AddOne);
    Check(SQL,'select @Scale(4)','[[5]]');
    SQL.UnbindFunction('scale');
    Check(SQL,'select @Scale(4)','[[16]]');
    SQL.Bind('Cost',[sqlDouble,sqlDouble],sqlDouble,Cost);
    SQL.Bind('Valid',[sqlText],sqlBoolean,Valid);
    SQL.Bind('LabelOf',[sqlText,sqlInt64],sqlText,LabelOf);
    SQL.Bind('Today',[],sqlDateTime,Today);
    SQL.Bind('DateEcho',[sqlDateTime],sqlDateTime,Echo);
    SQL.Bind('Echo',[sqlText],sqlText,Echo);
    SQL.Bind('Flag',[sqlBoolean],sqlBoolean,Echo);
    SQL.Bind('Absent',[],sqlText,Absent);
    SQL.Bind('Fail',[],sqlText,Fail);
    SQL.Bind('Wrong',[],sqlText,Today);
    SQL.Bind<Integer>('N',2);
    Names.Add('Ada@x');
    Names.Add('Bob');
    Names.Add('Eve@x');
    SQL.Bind('Names',Names);
    Check(SQL,'select @Cost(@N, 2.5)','[[5]]');
    Check(SQL,'select @Cost(@Scale(@N), 1.5)','[[12]]');
    Check(SQL,'select @Cost(2, 1 + 2 * 3)','[[14]]');
    Check(SQL,'select @Scale(9007199254740993)','[[36028797018963972]]');
    Check(SQL,'select @Scale(@Scale(2))','[[32]]');
    Check(SQL,'select @Scale(2*3+1)','[[28]]');
    Check(SQL,'select @LabelOf(Text, @Scale(LineNo)) as L from @Names where @Valid(Text)',
      '[["Ada@x:4"],["Eve@x:12"]]');
    Check(SQL,'select sum(@Cost(LineNo, @N)) as Total from @Names','[[12]]');
    Check(SQL,'select @Cost(sum(LineNo), 4) as Total from @Names','[[24]]');
    Check(SQL,'select @Valid(Text) as Ok, count(*) as N from @Names group by Ok order by Ok',
      '[[false,1],[true,2]]');
    Check(SQL,'select @Scale(LineNo) as X from @Names order by X desc','[[12],[8],[4]]');
    Check(SQL,'select @Flag(@Valid(''a@b'')), @Flag(false)','[[true,false]]');
    Check(SQL,'select @DateEcho(@Today())','[["2026-01-01"]]');
    Check(SQL,'select @Echo(''caf'#$E9'''), @Echo('''')','[["caf'#$E9'",""]]');
    Check(SQL,'select @Echo(@Absent())','[[null]]');
    Check(SQL,'select @Echo(@Echo(''a''))','[["a"]]');
    Check(SQL,'select @Scale(LineNo) as Price, Price + 1 as Total from @Names','[[4,5],[8,9],[12,13]]');
    Check(SQL,'select a.Text from @Names a join @Names b on a.LineNo=b.LineNo where @Valid(b.Text)',
      '[["Ada@x"],["Eve@x"]]');
    Check(SQL,'select @Scale(X) from (select LineNo as X from @Names)','[[4],[8],[12]]');
    Check(SQL,'select count(*) as N from @Names having @Scale(count(*)) > 2','[[3]]');
    Check(SQL,'select @Absent()','[[null]]');
    C.Calls := 0;
    Check(SQL,'select @Scale(NULL)','[[null]]');
    if C.Calls<>0 then raise Exception.Create('NULL called the function');
    Check(SQL,'create table t (x integer); insert into t values(3),(NULL); select @Scale(x) from t','[[12],[null]]');
    if C.Calls<>1 then raise Exception.Create('Wrong number of calls');
    Reject(SQL,'select @Scale()','expects');
    Reject(SQL,'select @Scale(1,2)','expects');
    Reject(SQL,'select @Scale(''x'')','argument');
    Reject(SQL,'select @Wrong()','result type');
    Reject(SQL,'select @Fail()','domain error');
    Check(SQL,'select @Scale(1)','[[4]]');
    Other.Bind('Method',[sqlInt64],sqlInt64,C.Scale);
    Check(Other,'select @Method(2)','[[8]]');
    FreeAndNil(C);
    Reject(SQL,'select @Scale(4)','destroyed');
    Reject(Other,'select @Method(2)','destroyed');
    Check(SQL,'select @Cost(2, 3)','[[6]]');
    Writeln('Functions OK');
  finally
    Other.Free;
    SQL.Free;
    C.Free;
    Names.Free;
  end;
end;

begin
  try
    Run;
  except
    on E:Exception do
    begin
      Writeln(E.Message);
      Halt(1);
    end;
  end;
end.
