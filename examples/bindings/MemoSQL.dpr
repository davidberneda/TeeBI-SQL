program MemoSQL;
uses System.Classes, Vcl.Forms, Vcl.StdCtrls, Vcl.Controls, TeeBISQL.Client;
type
  TDemo = class(TForm)
  private
    Output: TMemo;
    procedure Run(Sender: TObject);
  public
    constructor Create(AOwner: TComponent); override;
  end;

constructor TDemo.Create(AOwner: TComponent);
var Input: TMemo;
    Button: TButton;
begin
  inherited CreateNew(AOwner);
  Caption := 'TeeBI-SQL | Edit the lines and count again';
  Width := 600;
  Height := 450;
  Input := TMemo.Create(Self);
  Input.Name := 'Memo1';
  Input.Parent := Self;
  Input.Align := alTop;
  Input.Height := 180;
  Input.Lines.Text := 'Apple'#13#10'Pear'#13#10'Apple';
  Button := TButton.Create(Self);
  Button.Parent := Self;
  Button.Align := alBottom;
  Button.Caption := 'Count lines';
  Button.OnClick := Run;
  Output := TMemo.Create(Self);
  Output.Parent := Self;
  Output.Align := alClient;
  Output.ReadOnly := True;
  Run(nil);
end;

procedure TDemo.Run(Sender: TObject);
var SQL: TTeeBISQL;
begin
  SQL := TTeeBISQL.Create(Self);
  try
    Output.Text := SQL.Query('SELECT Text, COUNT(*) AS N FROM @Memo1.Lines GROUP BY Text','csv');
  finally
    SQL.Free;
  end;
end;

var Demo: TDemo;
begin
  Application.Initialize;
  Application.CreateForm(TDemo,Demo);
  Application.Run;
end.
