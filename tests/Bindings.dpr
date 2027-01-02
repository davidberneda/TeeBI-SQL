program Bindings;
{$IFDEF FPC}{$mode delphiunicode}{$ELSE}{$APPTYPE CONSOLE}{$ENDIF}
{$IF defined(MSWINDOWS) and not defined(FPC)}{$DEFINE TEST_VCL}{$ENDIF}
uses {$IFDEF TEST_VCL}Vcl.StdCtrls,{$ENDIF}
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
  TEntry = class(TPersistent)
  private
    FLabel: string;
  published
    property Title: string read FLabel;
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
    {$IFDEF TEST_VCL}Edit1: TEdit;{$ENDIF}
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

begin
  Root := TComponent.Create(nil);
  Lines := TStringList.Create;
  SQL := TTeeBISQL.Create(Root);
  try
    SQL.Bind<string>('Message','Hola');
    Check('Message','"rows":[["Hola"]]');
    {$IFDEF TEST_VCL}
    Edit1 := TEdit.Create(Root);
    Edit1.Name := 'Edit1';
    Edit1.Text := 'L''estiu';
    Check('Edit1.Text','"columns":["Value"],"rows":[["L''estiu"]]');
    Edit1.Text := '';
    Check('Edit1.Text','"rows":[[""]]');
    Edit1.Text := 'caf'#$E9;
    Check('Edit1.Text','"rows":[["caf'#$E9'"]]');
    Edit1.Free;
    Missing('Edit1.Text');
    {$ENDIF}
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
