[Setup]
AppId=Steema.TeeBI-SQL
AppName=TeeBI-SQL
AppPublisher=Steema Software
AppVersion={#Release}
DefaultDirName={localappdata}\Programs\TeeBI-SQL
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#Stage}
OutputBaseFilename=TeeBI-SQL-{#Release}-setup
UninstallDisplayName=TeeBI-SQL
[Files]
Source: "{#Stage}\TeeBISQL.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Stage}\teebi_sql.h"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Stage}\LICENSE*"; DestDir: "{app}"; Flags: ignoreversion
