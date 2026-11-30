param(
    [int]$ApiPort = 8000,
    [int]$SitePort = 5173
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendRoot = Join-Path $projectRoot 'backend'
$frontendReactRoot = Join-Path $projectRoot 'frontend-react'
$venvPython = Join-Path $backendRoot '.venv\Scripts\python.exe'

if (-not (Test-Path $venvPython)) {
    py -3.13 -m venv (Join-Path $backendRoot '.venv')
}

& $venvPython -m pip install -r (Join-Path $backendRoot 'requirements.txt')

# Appliquer les migrations avant de lancer l'API (champs profil, alertes, etc.).
Push-Location $backendRoot
try {
    & $venvPython manage.py migrate --noinput
} finally {
    Pop-Location
}

# Retire les offres qui ont atteint 8 jours avant de relancer l'application.
& $venvPython (Join-Path $backendRoot 'manage.py') supprimer_offres_anciennes

if (-not (Test-Path (Join-Path $frontendReactRoot 'node_modules'))) {
    npm install --prefix $frontendReactRoot
}

# Arrêter les instances Django/React déjà lancées avant de repartir.
& (Join-Path $projectRoot 'arreter.ps1')
Start-Sleep -Milliseconds 500

$npmCmd = (Get-Command npm.cmd -ErrorAction Stop).Source
Start-Process -FilePath $venvPython -ArgumentList 'manage.py', 'runserver', "127.0.0.1:$ApiPort" -WorkingDirectory $backendRoot
# npm.ps1 ne peut pas être lancé par Start-Process : on passe par cmd.exe + npm.cmd.
Start-Process -FilePath 'cmd.exe' -ArgumentList '/c', "`"$npmCmd`" run dev -- --port $SitePort" -WorkingDirectory $frontendReactRoot

Write-Host "Site : http://127.0.0.1:$SitePort"
Write-Host "API  : http://127.0.0.1:$ApiPort/api/"
