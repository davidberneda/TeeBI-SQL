program Bindings;
{$IFDEF FPC}{$mode delphiunicode}{$ELSE}{$APPTYPE CONSOLE}{$ENDIF}
{$IF defined(MSWINDOWS) and not defined(FPC)}{$DEFINE TEST_VCL}{$ENDIF}
uses {$IFDEF TEST_VCL}Vcl.StdCtrls, Vcl.Forms,{$ENDIF}
     {$IFDEF FPC}{$IFDEF UNIX}cwstring,{$ENDIF}Classes, SysUtils, Generics.Collections,
     {$ELSE}System.Classes, System.SysUtils, System.Generics.Collections,{$ENDIF}
     TeeBISQL.Client;

type
  TBox = class(TComponent)
  private
    FLines: TStrings;
  published
    property Lines: TStrings read FLines;
  end;
  {$IFNDEF TEST_VCL}
  TEdit = class(TComponent)
  private
    FText: UnicodeString;
  published
    property Text: UnicodeString read FText write FText;
  end;
  TListBox = class(TComponent)
  private
    FItems: TStrings;
  published
    property Items: TStrings read FItems;
  end;
  {$ENDIF}
  TEntry = class(TPersistent)
  private
    FLabel: string;
  published
    property Name: string read FLabel;
  end;
  TEntries = array of TEntry;
  TInts = array of Integer;
  TAmounts = array of Int64;
  TBooleans = array of Boolean;
  TDates = array of TDateTime;
  TTexts = array of UnicodeString;
  TPerson = record
    ID: Integer;
    Name: string;
  end;
  TPeople = array of TPerson;
var SQL: TTeeBISQL;
    Root: TComponent;
    Edit1: TEdit;
    ListBox1: TListBox;
    Employees: TEntries;
    Box: TBox;
    Lines: TStringList;
    IDs: TInts;
    Amounts: TAmounts;
    Flags: TBooleans;
    Dates: TDates;
    Texts: TTexts;
    Entries: TEntries;
    {$IFNDEF FPC}
    People: TPeople;
    List: TList<TPerson>;
    {$ENDIF}
    Objects: TObjectList<TEntry>;

procedure Check(const Source, Expected: string);
var S: string;
begin
  S := SQL.Query('select * from @'+Source);
  if Pos(Expected,S)=0 then raise Exception.Create(Source+' returned '+S);
end;

procedure Missing(const Source: string);
begin
  try
    SQL.Query('select * from @'+Source);
  except
    on E: Exception do
      if Pos('@'+Source,E.Message)>0 then Exit else raise;
  end;
  raise Exception.Create('Unexpected success: '+Source);
end;

procedure CheckRows(const Query, Expected: string);
var S: string;
begin
  S := SQL.Query(Query);
  if Pos('"rows":'+Expected+'}',S)=0 then raise Exception.Create(Query+' returned '+S);
end;

begin
  {$IFDEF TEST_VCL}
  Root := TForm.CreateNew(nil);
  {$ELSE}
  Root := TComponent.Create(nil);
  {$ENDIF}
  Lines := TStringList.Create;
  SQL := TTeeBISQL.Create(Root);
  try
    SQL.Bind<string>('Message','Hola');
    Check('Message','"rows":[["Hola"]]');
    Edit1 := TEdit.Create(Root);
    Edit1.Name := 'Edit1';
    Edit1.Text := 'L''estiu';
    Check('Edit1.Text','"columns":["Value"],"rows":[["L''estiu"]]');
    Edit1.Text := '';
    Check('Edit1.Text','"rows":[[""]]');
    Edit1.Text := 'caf'#$E9;
    Check('Edit1.Text','"rows":[["caf'#$E9'"]]');
    ListBox1 := TListBox.Create(Root);
    ListBox1.Name := 'ListBox1';
    {$IFDEF TEST_VCL}
    ListBox1.Parent := TForm(Root);
    {$ELSE}
    ListBox1.FItems := Lines;
    {$ENDIF}
    SetLength(Employees,2);
    Employees[0] := TEntry.Create;
    Employees[1] := TEntry.Create;
    try
      Employees[0].FLabel := 'Anna';
      Employees[1].FLabel := 'Pau';
      SQL.Bind<TEntries>('Employees',Employees);
      Edit1.Text := 'Anna';
      CheckRows('select * from @Employees where Name = @Edit1.Text','[["Anna"]]');
      Edit1.Text := 'Pau';
      CheckRows('select * from @Employees where Name = @Edit1.Text','[["Pau"]]');
      CheckRows('select Name from @Employees where Name in (@ListBox1.Items)','[]');
      ListBox1.Items.Add('Anna');
      CheckRows('select Name from @Employees where Name in (@ListBox1.Items)','[["Anna"]]');
      ListBox1.Items.Add('Other');
      CheckRows('select Name from @Employees where Name not in (@ListBox1.Items)','[["Pau"]]');
      ListBox1.Items.Add('Pau');
      CheckRows('select Name from @Employees where Name in (@ListBox1.Items)','[["Anna"],["Pau"]]');
      CheckRows('select @Edit1.Text as Label from @Employees','[["Pau"],["Pau"]]');
      SQL.Bind<Integer>('Factor',3);
      CheckRows('select sum(@Factor) as Total from @Employees','[[6]]');
      CheckRows('select Name from @Employees where Name = @Edit1.Text and Name in (@ListBox1.Items)','[["Pau"]]');
      ListBox1.Items.Clear;
      SQL.Unbind('Employees');
    finally
      Employees[1].Free;
      Employees[0].Free;
    end;
    Edit1.Free;
    Missing('Edit1.Text');
    Box := TBox.Create(Root);
    Box.Name := 'Box';
    Box.FLines := Lines;
    Check('Box.Lines','"rows":[]');
    Lines.Add('hello');
    Lines.Add('');
    Check('Box.Lines','hello');
    Check('Box.Lines','[2,""]');
    SQL.Bind('Alias',Box);
    SQL.Bind('Other',Box);
    Check('alias.Lines','hello');
    SQL.Bind('Box',Lines);
    Lines.Add('added');
    Check('Box','added');
    SQL.Unbind('Box');
    Check('Box.Lines','added');
    Missing('Box.Invalid');
    Box.Free;
    Missing('Alias.Lines');
    Missing('Other.Lines');
    Box := TBox.Create(Root);
    Box.Name := 'Box';
    Box.FLines := Lines;
    Check('Box.Lines','hello');
    FreeAndNil(Root);
    Missing('Box.Lines');
    SQL.Bind('Alias',Lines);
    Check('Alias','hello');
    SQL.Unbind('Alias');
    Lines.Free;
    Lines := nil;
    Missing('Alias');
    SetLength(Entries,2);
    Entries[0] := TEntry.Create;
    try
      Entries[0].FLabel := 'Fruit';
      SQL.Bind<TEntries>('Entries',Entries);
      Check('Entries','Fruit');
      Check('Entries','null');
      SQL.Unbind('Entries');
    finally
      Entries[0].Free;
    end;
    SetLength(Amounts,1);
    Amounts[0] := 9007199254740993;
    SQL.Bind<TAmounts>('Amounts',Amounts);
    Check('Amounts','9007199254740993');
    SetLength(Flags,1);
    Flags[0] := True;
    SQL.Bind<TBooleans>('Flags',Flags);
    Check('Flags','true');
    SetLength(Dates,1);
    Dates[0] := EncodeDate(2025,1,1);
    SQL.Bind<TDates>('Dates',Dates);
    Check('Dates','2025-01-01');
    SetLength(Texts,1);
    Texts[0] := 'caf'#$E9;
    SQL.Bind<TTexts>('Texts',Texts);
    Check('Texts','caf'#$E9);
    SetLength(IDs,2);
    IDs[0] := 12;
    SQL.Bind<TInts>('IDs',IDs);
    Check('IDs','12');
    IDs[0] := 42;
    Check('IDs','42');
    IDs := nil;
    Check('IDs','42');
    Objects := TObjectList<TEntry>.Create;
    try
      Objects.Add(TEntry.Create);
      Objects[0].FLabel := 'Berry';
      {$IFDEF FPC}
      SQL.BindList<TEntry>('Objects',Objects);
      {$ELSE}
      SQL.Bind('Objects',Objects);
      {$ENDIF}
      Check('Objects','Berry');
      Objects[0].FLabel := 'Pear';
      Check('Objects','Pear');
      SQL.Unbind('Objects');
    finally
      Objects.Free;
    end;
    {$IFNDEF FPC}
    SetLength(People,1);
    People[0].Name := 'Anna';
    SQL.Bind<TPeople>('People',People);
    Check('People','Anna');
    List := TList<TPerson>.Create;
    try
      List.Add(People[0]);
      SQL.Bind('List',List);
      Check('List','Anna');
      SQL.Unbind('List');
    finally
      List.Free;
    end;
    {$ENDIF}
    Writeln('Bindings OK');
  finally
    SQL.Free;
    Lines.Free;
    Root.Free;
  end;
end.
