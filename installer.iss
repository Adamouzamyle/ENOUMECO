[Setup]
AppName=Enoumeco
AppVersion=1.0
DefaultDirName={autopf}\Enoumeco
DefaultGroupName=Enoumeco
OutputDir=dist
OutputBaseFilename=Setup_Enoumeco
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "dist\Enoumeco\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Enoumeco"; Filename: "{app}\Enoumeco.exe"
Name: "{autodesktop}\Enoumeco"; Filename: "{app}\Enoumeco.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Créer un raccourci sur le Bureau"; GroupDescription: "Raccourcis :"

[Run]
Filename: "{app}\Enoumeco.exe"; Description: "Lancer Enoumeco"; Flags: nowait postinstall skipifsilent