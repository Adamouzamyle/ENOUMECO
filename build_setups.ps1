$ErrorActionPreference = 'Stop'
$root = 'C:\Projets\enoumeco'
$iscc = 'C:\Program Files\Inno Setup 7\ISCC.exe'
Set-Location $root

Write-Host "=== 0. Verification de l'environnement ===" -ForegroundColor Cyan
if (-not (Test-Path $iscc)) { throw "Inno Setup introuvable : $iscc" }
python --version
if ($LASTEXITCODE -ne 0) { throw "Python n'est pas disponible dans le venv active." }
if (-not (Test-Path "$root\server\EnoumecoServer.spec")) { throw "Spec serveur introuvable." }
if (-not (Test-Path "$root\client\EnoumecoClient.spec")) { throw "Spec client introuvable." }
if (-not (Test-Path "$root\server\setup_serveur.iss")) { throw "Script setup serveur introuvable." }
if (-not (Test-Path "$root\client\setup_client.iss")) { throw "Script setup client introuvable." }

Write-Host "=== 1. Verification du code modifie ===" -ForegroundColor Cyan
python -m py_compile client\views\student_list_view.py
if ($LASTEXITCODE -ne 0) { throw "Erreur de syntaxe dans student_list_view.py" }

Write-Host "=== 2. Nettoyage ===" -ForegroundColor Cyan
if (Test-Path server\build) { Remove-Item server\build -Recurse -Force }
if (Test-Path client\build) { Remove-Item client\build -Recurse -Force }

Write-Host "=== 3. Compilation du serveur ===" -ForegroundColor Cyan
Set-Location "$root\server"
python -m PyInstaller --noconfirm --clean EnoumecoServer.spec
if ($LASTEXITCODE -ne 0) { throw "Echec compilation serveur" }

Write-Host "=== 4. Copie de la PWA mobile dans dist ===" -ForegroundColor Cyan
$dstMobile = "$root\server\dist\EnoumecoServer\mobile"
if (Test-Path $dstMobile) { Remove-Item $dstMobile -Recurse -Force }
New-Item -ItemType Directory -Path $dstMobile | Out-Null
Copy-Item "$root\server\mobile\*" $dstMobile -Recurse -Force

Write-Host "=== 5. Compilation du client ===" -ForegroundColor Cyan
Set-Location "$root\client"
python -m PyInstaller --noconfirm --clean EnoumecoClient.spec
if ($LASTEXITCODE -ne 0) { throw "Echec compilation client" }

Write-Host "=== 6. Setup serveur ===" -ForegroundColor Cyan
Set-Location "$root\server"
& $iscc /Qp setup_serveur.iss
if ($LASTEXITCODE -ne 0) { throw "Echec setup serveur" }

Write-Host "=== 7. Setup client ===" -ForegroundColor Cyan
Set-Location "$root\client"
& $iscc /Qp setup_client.iss
if ($LASTEXITCODE -ne 0) { throw "Echec setup client" }

Write-Host "=== 8. Verification des livrables ===" -ForegroundColor Cyan
$setupServeur = "$root\server\setup\EnoumecoServeur_Setup.exe"
$setupClient  = "$root\client\setup\EnoumecoClient_Setup.exe"
if (-not (Test-Path $setupServeur)) { throw "Setup serveur non genere." }
if (-not (Test-Path $setupClient)) { throw "Setup client non genere." }
$tailleServeur = [math]::Round((Get-Item $setupServeur).Length / 1MB, 2)
$tailleClient  = [math]::Round((Get-Item $setupClient).Length / 1MB, 2)
Write-Host "`n=== Termine ===" -ForegroundColor Green
Write-Host "Serveur : $setupServeur ($tailleServeur Mo)"
Write-Host "Client  : $setupClient ($tailleClient Mo)"
