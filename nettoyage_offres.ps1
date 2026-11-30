param(
    [int]$Jours = 8,
    [switch]$Toutes,
    [switch]$Simulation,
    [switch]$Install,
    [string]$Heure = '03:00'
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendRoot = Join-Path $projectRoot 'backend'
$venvPython = Join-Path $backendRoot '.venv\Scripts\python.exe'

if (-not (Test-Path $venvPython)) {
    throw "Python introuvable : $venvPython"
}

$arguments = @('manage.py', 'supprimer_offres_anciennes', '--jours', "$Jours")
if ($Toutes) { $arguments += '--toutes' }
if ($Simulation) { $arguments += '--sec' }

Push-Location $backendRoot
try {
    & $venvPython @arguments
    if ($LASTEXITCODE -ne 0) { throw "Échec du nettoyage (code $LASTEXITCODE)." }
} finally {
    Pop-Location
}

if ($Install) {
    $taskName = 'StageUp - Nettoyage automatique des offres'
    $taskArgs = "manage.py supprimer_offres_anciennes --jours $Jours"
    if ($Toutes) { $taskArgs += ' --toutes' }

    $action = New-ScheduledTaskAction -Execute $venvPython -Argument $taskArgs -WorkingDirectory $backendRoot
    $trigger = New-ScheduledTaskTrigger -Daily -At $Heure
    $principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive

    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger `
        -Principal $principal -Force | Out-Null

    Write-Host "Tâche planifiée installée : $taskName (chaque jour à $Heure)."
}

if (-not $Install) {
    Write-Host 'Nettoyage terminé. Ajoutez -Install pour le planifier chaque jour.'
}
