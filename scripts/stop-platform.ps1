[CmdletBinding()]
param(
    [switch]$IncludeLabs
)

$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$RunDir = Join-Path $Root 'tmp\local'
$labManager = Join-Path $PSScriptRoot 'lab_manager.py'
$Python = Join-Path $Root '.venv\Scripts\python.exe'
$BackendPort = 8000
$FrontendPort = 5173
$ProjectAppName = 'LKS CTF Training Lab 2027'
$ProjectTitle = '<title>LKS CTF Training Lab 2027</title>'

function Get-ProcessSnapshot {
    return @(Get-CimInstance Win32_Process | Select-Object ProcessId, ParentProcessId, Name, CommandLine)
}

function Get-ProcessById([int]$ProcessId, $Snapshot) {
    return ($Snapshot | Where-Object { $_.ProcessId -eq $ProcessId } | Select-Object -First 1)
}

function Test-ProjectPathProcess($Process) {
    if ($null -eq $Process) {
        return $false
    }
    $commandLine = [string]$Process.CommandLine
    return ($commandLine.IndexOf($Root, [System.StringComparison]::OrdinalIgnoreCase) -ge 0)
}

function Test-BackendProcessCommand($Process) {
    if ($null -eq $Process) {
        return $false
    }
    $name = [string]$Process.Name
    $commandLine = [string]$Process.CommandLine
    return ($name -match '^python(\.exe)?$' -and $commandLine -match '(uvicorn|app\.main:app)')
}

function Test-FrontendProcessCommand($Process) {
    if ($null -eq $Process) {
        return $false
    }
    $name = [string]$Process.Name
    $commandLine = [string]$Process.CommandLine
    return ($name -match '^node(\.exe)?$' -and $commandLine -match 'vite' -and $commandLine -match "$FrontendPort")
}

function Test-ProjectBackendEndpoint {
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:$BackendPort/api/health" -TimeoutSec 2 -ErrorAction Stop
        return ($health.status -eq 'ok' -and $health.database -eq 'ok' -and $health.app -eq $ProjectAppName)
    }
    catch {
        return $false
    }
}

function Test-ProjectFrontendEndpoint {
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:$FrontendPort/" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
        return ($response.StatusCode -eq 200 -and ([string]$response.Content).IndexOf($ProjectTitle, [System.StringComparison]::OrdinalIgnoreCase) -ge 0)
    }
    catch {
        return $false
    }
}

function Test-ManagedProcess($Process) {
    if ($null -eq $Process) {
        return $false
    }
    if (Test-ProjectPathProcess $Process) {
        return $true
    }
    if ((Test-BackendProcessCommand $Process) -and (Test-ProjectBackendEndpoint)) {
        return $true
    }
    if ((Test-FrontendProcessCommand $Process) -and (Test-ProjectFrontendEndpoint)) {
        return $true
    }
    return $false
}

function Get-TreeIds([int]$RootProcessId, $Snapshot) {
    $seen = New-Object 'System.Collections.Generic.HashSet[int]'
    $ordered = New-Object 'System.Collections.Generic.List[int]'
    $queue = New-Object 'System.Collections.Generic.Queue[int]'
    $queue.Enqueue($RootProcessId)
    while ($queue.Count -gt 0) {
        $current = $queue.Dequeue()
        if (-not $seen.Add($current)) {
            continue
        }
        $ordered.Add($current)
        $children = @($Snapshot | Where-Object { $_.ParentProcessId -eq $current })
        foreach ($child in $children) {
            $childId = [int]$child.ProcessId
            if (-not $seen.Contains($childId)) {
                $queue.Enqueue($childId)
            }
        }
    }
    return $ordered
}

$snapshot = Get-ProcessSnapshot
$roots = New-Object 'System.Collections.Generic.HashSet[int]'

foreach ($pidName in @('backend.pid', 'frontend.pid')) {
    $pidFile = Join-Path $RunDir $pidName
    if (-not (Test-Path -LiteralPath $pidFile -PathType Leaf)) {
        continue
    }
    $raw = (Get-Content -LiteralPath $pidFile -Raw).Trim()
    if ($raw -match '^\d+$') {
        $trackedId = [int]$raw
        $trackedProcess = Get-ProcessById -ProcessId $trackedId -Snapshot $snapshot
        if ($null -ne $trackedProcess) {
            if (Test-ManagedProcess $trackedProcess) {
                [void]$roots.Add($trackedId)
            }
            else {
                Write-Host "[WARN] PID $trackedId dari $pidName tidak dapat diverifikasi sebagai proses proyek ini; tidak dihentikan." -ForegroundColor Yellow
            }
        }
    }
    Remove-Item -LiteralPath $pidFile -ErrorAction SilentlyContinue
}

foreach ($port in @($BackendPort, $FrontendPort)) {
    $connections = @(Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue)
    foreach ($connection in $connections) {
        $listenerId = [int]$connection.OwningProcess
        $listener = Get-ProcessById -ProcessId $listenerId -Snapshot $snapshot
        if ($null -eq $listener) {
            continue
        }
        if ($roots.Contains($listenerId)) {
            continue
        }
        $identified = $false
        if ($port -eq $BackendPort) {
            $identified = ((Test-BackendProcessCommand $listener) -and (Test-ProjectBackendEndpoint))
        }
        elseif ($port -eq $FrontendPort) {
            $identified = ((Test-FrontendProcessCommand $listener) -and (Test-ProjectFrontendEndpoint))
        }
        if ($identified) {
            [void]$roots.Add($listenerId)
        }
        else {
            Write-Host "[WARN] Port $port sedang dipakai proses lain atau tidak dapat diverifikasi ($($listener.Name), PID $listenerId); tidak dihentikan." -ForegroundColor Yellow
        }
    }
}

if ($roots.Count -eq 0) {
    Write-Host "[INFO] Tidak ada proses backend/frontend proyek yang sedang berjalan atau tercatat." -ForegroundColor Cyan
}
else {
    $allIds = New-Object 'System.Collections.Generic.HashSet[int]'
    foreach ($rootId in $roots) {
        $tree = Get-TreeIds -RootProcessId $rootId -Snapshot $snapshot
        foreach ($processId in $tree) {
            [void]$allIds.Add([int]$processId)
        }
    }
    $orderedIds = @($allIds)
    [array]::Reverse($orderedIds)
    $stopped = 0
    foreach ($processId in $orderedIds) {
        if ($processId -eq $PID) {
            continue
        }
        try {
            Stop-Process -Id $processId -Force -ErrorAction Stop
            $stopped++
        }
        catch {
            Write-Host "[WARN] Gagal menghentikan PID $processId : $($_.Exception.Message)" -ForegroundColor Yellow
        }
    }
    Write-Host "[OK] Menghentikan $stopped proses backend/frontend proyek." -ForegroundColor Green
}

$deadline = (Get-Date).AddSeconds(10)
do {
    $busyPorts = @()
    foreach ($port in @($BackendPort, $FrontendPort)) {
        $connections = @(Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue)
        if ($connections.Count -gt 0) {
            $busyPorts += $port
        }
    }
    if ($busyPorts.Count -eq 0) {
        break
    }
    Start-Sleep -Milliseconds 300
}
while ((Get-Date) -lt $deadline)

if ($busyPorts.Count -eq 0) {
    Write-Host "[OK] Port $BackendPort dan $FrontendPort sudah bebas." -ForegroundColor Green
}
else {
    Write-Host "[WARN] Port masih listen: $($busyPorts -join ', '). Periksa apakah dipakai proses lain." -ForegroundColor Yellow
}

if ($IncludeLabs) {
    if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
        Write-Host "[WARN] Python virtual environment tidak ditemukan; lab Docker tidak dihentikan." -ForegroundColor Yellow
    }
    elseif (-not (Test-Path -LiteralPath $labManager -PathType Leaf)) {
        Write-Host "[WARN] scripts\lab_manager.py tidak ditemukan; lab Docker tidak dihentikan." -ForegroundColor Yellow
    }
    else {
        $dockerCommand = Get-Command docker -ErrorAction SilentlyContinue
        if ($null -eq $dockerCommand) {
            Write-Host "[WARN] Docker CLI tidak tersedia; tidak ada lab Docker yang dihentikan." -ForegroundColor Yellow
        }
        else {
            & $dockerCommand.Source info *> $null
            if ($LASTEXITCODE -ne 0) {
                Write-Host "[WARN] Docker daemon tidak tersedia; tidak ada lab Docker yang dihentikan." -ForegroundColor Yellow
            }
            else {
                Push-Location -LiteralPath $Root
                try {
                    & $Python $labManager stop all
                    $labCode = $LASTEXITCODE
                }
                finally {
                    Pop-Location
                }
                if ($labCode -ne 0) {
                    Write-Host "[WARN] Sebagian lab Docker gagal dihentikan (exit $labCode)." -ForegroundColor Yellow
                }
            }
        }
    }
}

exit 0
