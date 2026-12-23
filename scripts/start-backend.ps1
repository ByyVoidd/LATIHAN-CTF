[CmdletBinding()]
param(
    [switch]$Background,
    [switch]$Reload
)

$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$BackendDir = Join-Path $Root 'backend'
$Python = Join-Path $Root '.venv\Scripts\python.exe'
$EnvFile = Join-Path $Root '.env'
$HealthUrl = 'http://127.0.0.1:8001/api/health'
$Port = 8001

function Fail([string]$Message) {
    Write-Host "[ERROR] $Message" -ForegroundColor Red
    exit 1
}

function Test-ListeningPort([int]$LocalPort) {
    $connections = Get-NetTCPConnection -State Listen -LocalPort $LocalPort -ErrorAction SilentlyContinue
    return ($null -ne $connections)
}

function Get-BackendHealth {
    try {
        return Invoke-RestMethod -Uri $HealthUrl -TimeoutSec 2 -ErrorAction Stop
    }
    catch {
        return $null
    }
}

if (-not (Test-Path -LiteralPath $BackendDir -PathType Container)) {
    Fail "Folder backend tidak ditemukan: $BackendDir"
}
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    Fail "Virtual environment tidak ditemukan: $Python. Jalankan: py -3.12 -m venv .venv lalu install backend[dev]."
}
if (-not (Test-Path -LiteralPath $EnvFile -PathType Leaf)) {
    Fail "File .env belum ada. Salin .env.example menjadi .env lalu isi SESSION_SECRET dan FLAG_PEPPER dengan nilai acak lokal minimal 32 karakter. Jangan commit .env."
}

$depOutput = & $Python -c "import fastapi, uvicorn, sqlalchemy, alembic, pydantic_settings, argon2, yaml; print('deps-ok')" 2>&1
if ($LASTEXITCODE -ne 0 -or (($depOutput | Out-String) -notmatch 'deps-ok')) {
    Fail "Dependency backend belum lengkap. Jalankan: .\.venv\Scripts\python.exe -m pip install -e .\backend[dev]"
}

$cfgOutput = & $Python -c "import sys; sys.path.insert(0, 'backend'); from app.core.config import get_settings; s=get_settings(); print(str(s.app_host) + '|' + str(s.app_port) + '|' + str(s.app_env))" 2>&1
if ($LASTEXITCODE -ne 0) {
    Fail "Konfigurasi .env tidak valid. Periksa SESSION_SECRET/FLAG_PEPPER (acak, minimal 32 karakter, berbeda), FRONTEND_ORIGIN, dan LAB_BIND_HOST. Nilai konfigurasi tidak ditampilkan demi keamanan."
}
$cfgParts = (($cfgOutput | Out-String).Trim()).Split('|')
if ($cfgParts.Count -lt 3) {
    Fail "Tidak dapat membaca konfigurasi backend dari .env."
}
if ($cfgParts[0] -ne '127.0.0.1' -or $cfgParts[1] -ne '8001') {
    Fail "APP_HOST/APP_PORT harus 127.0.0.1:8001 agar sesuai proxy Vite di frontend/vite.config.ts."
}

$dbOutput = & $Python -c "import sys; sys.path.insert(0, 'backend'); from app.core.config import get_settings; from sqlalchemy import create_engine, inspect, text; s=get_settings(); e=create_engine(s.sqlalchemy_database_url); tables=inspect(e).get_table_names(); ok=('alembic_version' in tables and 'challenges' in tables); n=e.connect().execute(text('select count(*) from challenges')).scalar() if ok else 0; print(('migrated' if ok else 'unmigrated') + ' ' + str(n)); e.dispose()" 2>&1
if ($LASTEXITCODE -ne 0) {
    Fail "Database tidak dapat diakses. Jalankan migrasi: .\.venv\Scripts\python.exe scripts\migrate.py"
}
$dbText = ($dbOutput | Out-String).Trim()
if ($dbText -notmatch '^migrated\s+[1-9]') {
    Fail "Database belum dimigrasi atau belum di-seed. Jalankan scripts\migrate.py lalu scripts\seed_db.py --category <kategori>."
}

$existingHealth = Get-BackendHealth
if ($null -ne $existingHealth -and $existingHealth.status -eq 'ok') {
    Write-Host "[OK] Backend sudah berjalan di http://127.0.0.1:8001 (database=$($existingHealth.database), challenges_active=$($existingHealth.challenges_active))." -ForegroundColor Green
    exit 0
}
if (Test-ListeningPort $Port) {
    Fail "Port 8001 sudah dipakai proses lain. Hentikan proses tersebut atau jalankan scripts\stop-platform.ps1."
}

$uvicornArgs = @('-m', 'uvicorn', 'app.main:app', '--app-dir', 'backend', '--host', '127.0.0.1', '--port', '8001')
if ($Reload) {
    $uvicornArgs += '--reload'
}

if (-not $Background) {
    Write-Host "[INFO] Menjalankan backend di foreground pada http://127.0.0.1:8001. Tekan Ctrl+C untuk berhenti." -ForegroundColor Cyan
    Push-Location -LiteralPath $Root
    try {
        & $Python @uvicornArgs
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
$stdoutLog = Join-Path $logDir 'backend.out.log'
$stderrLog = Join-Path $logDir 'backend.err.log'
$pidFile = Join-Path $runDir 'backend.pid'

$process = Start-Process -FilePath $Python -ArgumentList $uvicornArgs -WorkingDirectory $Root -WindowStyle Hidden -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog -PassThru
Set-Content -LiteralPath $pidFile -Value $process.Id -Encoding Ascii

$deadline = (Get-Date).AddSeconds(30)
$healthy = $false
while ((Get-Date) -lt $deadline) {
    if ($process.HasExited) {
        break
    }
    Start-Sleep -Milliseconds 500
    $health = Get-BackendHealth
    if ($null -ne $health -and $health.status -eq 'ok') {
        $healthy = $true
        break
    }
}

if (-not $healthy) {
    if (-not $process.HasExited) {
        try {
            Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
        }
        catch {
        }
    }
    Remove-Item -LiteralPath $pidFile -ErrorAction SilentlyContinue
    Write-Host "[ERROR] Backend gagal siap dalam 30 detik." -ForegroundColor Red
    if (Test-Path -LiteralPath $stderrLog) {
        Get-Content -LiteralPath $stderrLog -Tail 20 | ForEach-Object { Write-Host "  $_" }
    }
    if (Test-Path -LiteralPath $stdoutLog) {
        Get-Content -LiteralPath $stdoutLog -Tail 20 | ForEach-Object { Write-Host "  $_" }
    }
    exit 1
}

Write-Host "[OK] Backend berjalan di http://127.0.0.1:8001 (PID $($process.Id))." -ForegroundColor Green
Write-Host "     Log: $stdoutLog"
Write-Host "     Hentikan: .\scripts\stop-platform.ps1"
exit 0
