$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

# Arrêter les instances Django/React du projet, y compris les processus orphelins
# restés sur un port décalé (5174, etc.) dont le terminal parent a disparu.
$serverPattern = 'manage\.py runserver|npm run dev|vite\.js|vite --host'
$ancestors = @()
$currentId = $PID
while ($currentId) {
    $ancestors += [int]$currentId
    $currentProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $currentId" -ErrorAction SilentlyContinue
    if (-not $currentProcess) { break }
    $currentId = $currentProcess.ParentProcessId
}
$found = @(Get-CimInstance Win32_Process | Where-Object {
    $_.ProcessId -notin $ancestors -and $_.CommandLine -and
    $_.CommandLine.Contains($projectRoot) -and $_.CommandLine -match $serverPattern
})
$processes = @($found)
foreach ($process in $found) {
    $parentId = $process.ParentProcessId
    for ($level = 0; $level -lt 5 -and $parentId; $level++) {
        $parent = Get-CimInstance Win32_Process -Filter "ProcessId = $parentId" -ErrorAction SilentlyContinue
        if (-not $parent -or $parent.ProcessId -in $ancestors) { break }
        if ($parent.CommandLine -match 'npm|vite|manage\.py runserver') {
            $processes += $parent
        }
        $parentId = $parent.ParentProcessId
    }
}
$nodeIds = @($processes | Where-Object Name -eq 'node.exe' | Select-Object -ExpandProperty ProcessId)
$processes += @(Get-CimInstance Win32_Process -Filter "Name = 'esbuild.exe'" |
    Where-Object { $nodeIds -contains $_.ParentProcessId })
$processes = $processes | Sort-Object ProcessId -Unique

if ($processes.Count -eq 0) {
    Write-Host 'Aucun serveur Django/React a arreter.'
} else {
    foreach ($process in $processes) {
        Write-Host "Arret du processus $($process.ProcessId) ($($process.Name))"
        Stop-Process -Id $process.ProcessId -Force -ErrorAction SilentlyContinue
    }
    Write-Host "$($processes.Count) processus arretes."
}
