program TeeBISQLDemo;

uses
  System.SysUtils, System.Classes, System.UITypes, System.IOUtils,
  System.Types, Posix.Dlfcn, Androidapi.Helpers, Androidapi.JNIBridge,
  FMX.Forms, FMX.Types, FMX.Controls, FMX.StdCtrls, FMX.Memo, FMX.ScrollBox;

{$R *.res}

type
  TDemo = class(TForm)
  private
    Editor, Output: TMemo;
    DB: Pointer;
    Lib: NativeUInt;
    Query: function(Session: Pointer; SQL,FormatName: PAnsiChar): PAnsiChar; cdecl;
    Error: function(Session: Pointer): PAnsiChar; cdecl;
    ReleaseText: procedure(P: Pointer); cdecl;
    CloseDB: procedure(Session: Pointer); cdecl;
    function Symbol(const Name: UTF8String): Pointer;
    procedure Run(Sender: TObject);
  public
    constructor Create(AOwner: TComponent); override;
    destructor Destroy; override;
  end;

function TDemo.Symbol(const Name: UTF8String): Pointer;
begin
  Result:=dlsym(Lib,PAnsiChar(Name));
  if Result=nil then raise Exception.Create('Missing symbol '+string(Name));
end;

constructor TDemo.Create(AOwner: TComponent);
var
  Title: TLabel;
  Button: TButton;
  Init: function(VM,Context: Pointer): Integer; cdecl;
  OpenDB: function: Pointer; cdecl;
  Load: function(Session: Pointer; Name,Path: PAnsiChar): Integer; cdecl;
  Path: string;
  Context: Pointer;
begin
  inherited CreateNew(AOwner);
  Padding.Rect:=TRectF.Create(18,44,18,24);
  Title:=TLabel.Create(Self);
  Title.Parent:=Self;
  Title.Align:=TAlignLayout.Top;
  Title.Height:=60;
  Title.StyledSettings:=[];
  Title.TextSettings.Font.Size:=21;
  Title.TextSettings.FontColor:=$FF147D8A;
  Title.Text:='TeeBI-SQL   /   Android';
  Editor:=TMemo.Create(Self);
  Editor.Parent:=Self;
  Editor.Position.Y:=70;
  Editor.Align:=TAlignLayout.Top;
  Editor.Height:=170;
  Editor.Text:='SELECT Country, SUM(Amount) AS Total'+sLineBreak+
               'FROM Sales GROUP BY Country'+sLineBreak+'ORDER BY Country';
  Button:=TButton.Create(Self);
  Button.Parent:=Self;
  Button.Position.Y:=260;
  Button.Align:=TAlignLayout.Top;
  Button.Height:=52;
  Button.Margins.Top:=12;
  Button.Margins.Bottom:=12;
  Button.Text:='Run SQL';
  Button.OnClick:=Run;
  Output:=TMemo.Create(Self);
  Output.Parent:=Self;
  Output.Align:=TAlignLayout.Client;
  Output.ReadOnly:=True;
  try
    Lib:=dlopen('libTeeBISQL.so',RTLD_NOW);
    if Lib=0 then raise Exception.Create(string(UTF8String(dlerror)));
    @Init:=Symbol('teebi_android_init');
    Context:=TJNIResolver.NewGlobalRef((TAndroidHelper.Context.getApplicationContext as ILocalObject).GetObjectID);
    if Init(System.JavaMachine,Context)<>0 then raise Exception.Create('Android initialization failed');
    @OpenDB:=Symbol('teebi_open');
    @CloseDB:=Symbol('teebi_close');
    @Load:=Symbol('teebi_import');
    @Query:=Symbol('teebi_query_format');
    @Error:=Symbol('teebi_error');
    @ReleaseText:=Symbol('teebi_free');
    DB:=OpenDB();
    if DB=nil then raise Exception.Create('Could not open database');
    Path:=TPath.Combine(TPath.GetDocumentsPath,'sales.csv');
    TFile.WriteAllText(Path,'Country,Amount'#10'UK,10'#10'UK,20'#10'US,1'#10,TEncoding.ASCII);
    if Load(DB,'Sales',PAnsiChar(UTF8String(Path)))<>0 then raise Exception.Create(UTF8ToString(Error(DB)));
    Run(nil);
  except
    on E:Exception do
    begin
      Button.Enabled:=False;
      Output.Text:=E.Message;
    end;
  end;
end;

procedure TDemo.Run(Sender: TObject);
var P:PAnsiChar;
begin
  P:=Query(DB,PAnsiChar(UTF8String(Editor.Text)),'csv');
  if P=nil then Output.Text:=UTF8ToString(Error(DB))
  else
  try
    Output.Text:=UTF8ToString(P);
  finally
    ReleaseText(P);
  end;
end;

destructor TDemo.Destroy;
begin
  if DB<>nil then CloseDB(DB);
  inherited;
end;

var Demo: TDemo;
begin
  Application.Initialize;
  Application.CreateForm(TDemo,Demo);
  Application.Run;
end.
