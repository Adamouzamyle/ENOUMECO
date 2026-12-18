[Setup]
AppName=Enoumeco Serveur
AppVersion=1.0
DefaultDirName=C:\EnoumecoServeur
UsePreviousAppDir=no
DefaultGroupName=Enoumeco
OutputDir=setup
OutputBaseFilename=EnoumecoServeur_Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=C:\Projets\enoumeco\client\assets\icons\Icone Enoumeco.ico

[Files]
Source: "dist\EnoumecoServer\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs
; Source: "dist\EnoumecoRender\*"; DestDir: "{app}\EnoumecoRender"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "enoumeco.db"; DestDir: "{app}"; Flags: onlyifdoesntexist
Source: "mobile\*"; DestDir: "{app}\mobile"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "uploads\*"; DestDir: "{app}\uploads"; Flags: recursesubdirs createallsubdirs onlyifdoesntexist uninsneveruninstall
Source: "C:\Projets\enoumeco\client\assets\icons\Icone Enoumeco.ico"; DestDir: "{app}"; DestName: "enoumeco.ico"; Flags: ignoreversion

[Dirs]
Name: "{app}\uploads"; Flags: uninsneveruninstall

[Icons]
Name: "{group}\Enoumeco Serveur"; Filename: "{app}\EnoumecoServer.exe"; IconFilename: "{app}\enoumeco.ico"
Name: "{autodesktop}\Enoumeco Serveur"; Filename: "{app}\EnoumecoServer.exe"; IconFilename: "{app}\enoumeco.ico"

[Run]
Filename: "{app}\EnoumecoServer.exe"; Description: "Lancer Enoumeco Serveur"; Flags: nowait postinstall skipifsilent

