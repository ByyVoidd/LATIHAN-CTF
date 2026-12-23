[CmdletBinding()]
param(
    [switch]$Background
)

$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$FrontendDir = Join-Path $Root 'frontend'
$PackageJson = Join-Path $FrontendDir 'package.json'
$NodeModules = Join-Path $FrontendDir 'node_modules'
$ViteBin = Join-Path $NodeModules 'vite\bin\vite.js'
$Port = 5173
$FrontendUrl = 'http://127.0.0.1:5173/'

function Fail([string]$Message) {
    Write-Host "[ERROR] $Message" -ForegroundColor Red
    exit 1
}

function Test-ListeningPort([int]$LocalPort) {
    $connections = Get-NetTCPConnection -State Listen -LocalPort $LocalPort -ErrorAction SilentlyContinue
    return ($null -ne $connections)
}

function Test-FrontendReady {
    try {
        $response = Invoke-WebRequest -Uri $FrontendUrl -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
        return ($response.StatusCode -eq 200 -and $response.Content -match 'id="root"')
    }
    catch {
        return $false
    }
}

if (-not (Test-Path -LiteralPath $FrontendDir -PathType Container)) {
    Fail "Folder frontend tidak ditemukan: $FrontendDir"
}
if (-not (Test-Path -LiteralPath $PackageJson -PathType Leaf)) {
    Fail "package.json frontend tidak ditemukan: $PackageJson"
}
$npmCommand = Get-Command npm.cmd -ErrorAction SilentlyContinue
if ($null -eq $npmCommand) {
    Fail "npm.cmd tidak ditemukan di PATH. Pasang Node.js LTS terlebih dahulu."
}
$nodeCommand = Get-Command node.exe -ErrorAction SilentlyContinue
if ($null -eq $nodeCommand) {
    Fail "node.exe tidak ditemukan di PATH. Pasang Node.js LTS terlebih dahulu."
}
if (-not (Test-Path -LiteralPath $NodeModules -PathType Container)) {
    Fail "node_modules belum ada. Jalankan: cd frontend; npm ci"
}
if (-not (Test-Path -LiteralPath $ViteBin -PathType Leaf)) {
    Fail "Dependency Vite tidak ditemukan di node_modules. Jalankan: cd frontend; npm ci"
}

if (Test-FrontendReady) {
    Write-Host "[OK] Frontend sudah berjalan di http://localhost:5173." -ForegroundColor Green
    exit 0
}
if (Test-ListeningPort $Port) {
    Fail "Port 5173 sudah dipakai proses lain. Hentikan proses tersebut atau jalankan scripts\stop-platform.ps1."
}

if (-not $Background) {
    Write-Host "[INFO] Menjalankan frontend Vite di foreground pada http://localhost:5173. Tekan Ctrl+C untuk berhenti." -ForegroundColor Cyan
    Push-Location -LiteralPath $FrontendDir
    try {
        & $npmCommand.Source run dev -- --host 127.0.0.1 --port 5173 --strictPort
        $code = $LASTEXITCODE
    }
    finally {
        Pop-Location
    }
    exit $code
}

$runDir = Join-Path $Root 'tmp\local'
$logDir = Join-Path $runDir 'logs'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$stdoutLog = Join-Path $logDir 'frontend.out.log'
$stderrLog = Join-Path $logDir 'frontend.err.log'
$pidFile = Join-Path $runDir 'frontend.pid'

$process = Start-Process -FilePath $nodeCommand.Source -ArgumentList @('node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', '5173', '--strictPort') -WorkingDirectory $FrontendDir -WindowStyle Hidden -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog -PassThru
Set-Content -LiteralPath $pidFile -Value $process.Id -Encoding Ascii

$deadline = (Get-Date).AddSeconds(30)
$ready = $false
while ((Get-Date) -lt $deadline) {
    if ($process.HasExited) {
        break
    }
    Start-Sleep -Milliseconds 500
    if (Test-FrontendReady) {
        $ready = $true
        break
    }
}

if (-not $ready) {
    if (-not $process.HasExited) {
        try {
            Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
        }
        catch {
        }
    }
    Remove-Item -LiteralPath $pidFile -ErrorAction SilentlyContinue
    Write-Host "[ERROR] Frontend gagal siap dalam 30 detik." -ForegroundColor Red
    if (Test-Path -LiteralPath $stderrLog) {
        Get-Content -LiteralPath $stderrLog -Tail 20 | ForEach-Object { Write-Host "  $_" }
    }
    if (Test-Path -LiteralPath $stdoutLog) {
        Get-Content -LiteralPath $stdoutLog -Tail 20 | ForEach-Object { Write-Host "  $_" }
    }
    exit 1
}

Write-Host "[OK] Frontend berjalan di http://localhost:5173 (PID $($process.Id))." -ForegroundColor Green
Write-Host "     Log: $stdoutLog"
Write-Host "     Hentikan: .\scripts\stop-platform.ps1"
exit 0
