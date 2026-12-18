[Setup]
AppName=Enoumeco Client
AppVersion=1.0
DefaultDirName=C:\EnoumecoClient
UsePreviousAppDir=no
DefaultGroupName=Enoumeco
OutputDir=setup
OutputBaseFilename=EnoumecoClient_Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=assets\icons\Icone Enoumeco.ico

[Files]
Source: "dist\EnoumecoClient\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs
Source: "assets\icons\Icone Enoumeco.ico"; DestDir: "{app}"; DestName: "enoumeco.ico"; Flags: ignoreversion

[Icons]
Name: "{group}\Enoumeco Client"; Filename: "{app}\EnoumecoClient.exe"; IconFilename: "{app}\enoumeco.ico"
Name: "{autodesktop}\Enoumeco Client"; Filename: "{app}\EnoumecoClient.exe"; IconFilename: "{app}\enoumeco.ico"

[Run]
Filename: "{app}\EnoumecoClient.exe"; Description: "Lancer Enoumeco Client"; Flags: nowait postinstall skipifsilent