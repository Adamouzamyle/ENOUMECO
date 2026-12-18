# ============================================
# 1. INSTALLATION DE PYINSTALLER SI ABSENT
# ============================================
Write-Host "=== Verification de PyInstaller ==="
python -m PyInstaller --version 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "PyInstaller absent, installation..."
    pip install pyinstaller
}

# ============================================
# 2. GENERATION DE L'EXECUTABLE (PyInstaller)
# ============================================
Write-Host "`n=== Generation de l'executable ==="
python -m PyInstaller `
    --name "EnoumecoClient" `
    --windowed `
    --onedir `
    --add-data "assets;assets" `
    --add-data "mobile;mobile" `
    --icon "assets\images\logo Enoumeco.png" `
    main.py

if ($LASTEXITCODE -ne 0) {
    Write-Host "Erreur lors de la generation de l'executable."
    exit 1
}
Write-Host "Executable genere : dist\EnoumecoClient\EnoumecoClient.exe"

# ============================================
# 3. CREATION DU SCRIPT INNO SETUP
# ============================================
Write-Host "`n=== Creation du script Inno Setup ==="
$iss = @"
[Setup]
AppName=Enoumeco
AppVersion=1.0
AppPublisher=Enoumeco
DefaultDirName={autopf}\Enoumeco
DefaultGroupName=Enoumeco
OutputDir=installer
OutputBaseFilename=EnoumecoSetup
Compression=lzma
SolidCompression=yes
PrivilegesRequired=admin

[Files]
Source: "dist\EnoumecoClient\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Enoumeco"; Filename: "{app}\EnoumecoClient.exe"
Name: "{commondesktop}\Enoumeco"; Filename: "{app}\EnoumecoClient.exe"

[Run]
Filename: "{app}\EnoumecoClient.exe"; Description: "Lancer Enoumeco"; Flags: nowait postinstall skipifsilent
"@
Set-Content -Path "installer.iss" -Value $iss -Encoding UTF8
Write-Host "Script Inno Setup cree : installer.iss"

# ============================================
# 4. GENERATION DE L'INSTALLATEUR (.exe)
# ============================================
Write-Host "`n=== Generation de l'installateur ==="
$inno = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
if ($inno) {
    & $inno.Source "installer.iss"
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Installateur genere : installer\EnoumecoSetup.exe"
    } else {
        Write-Host "Erreur lors de la generation de l'installateur."
    }
} else {
    Write-Host "Inno Setup non trouve (ISCC.exe)."
    Write-Host "Installez Inno Setup depuis https://jrsoftware.org/isinfo.php"
    Write-Host "Puis relancez : ISCC.exe installer.iss"
}