[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$BackendScript = Join-Path $PSScriptRoot 'start-backend.ps1'
$FrontendScript = Join-Path $PSScriptRoot 'start-frontend.ps1'
$HealthScript = Join-Path $PSScriptRoot 'health-check.ps1'

function Fail([string]$Message) {
    Write-Host "[ERROR] $Message" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path -LiteralPath $BackendScript -PathType Leaf)) {
    Fail "Script backend tidak ditemukan: $BackendScript"
}
if (-not (Test-Path -LiteralPath $FrontendScript -PathType Leaf)) {
    Fail "Script frontend tidak ditemukan: $FrontendScript"
}
if (-not (Test-Path -LiteralPath $HealthScript -PathType Leaf)) {
    Fail "Script health check tidak ditemukan: $HealthScript"
}

Write-Host "[INFO] Menyiapkan backend lokal..." -ForegroundColor Cyan
& $BackendScript -Background
if ($LASTEXITCODE -ne 0) {
    Fail "Backend gagal dijalankan. Periksa pesan di atas."
}

Write-Host "[INFO] Menyiapkan frontend lokal..." -ForegroundColor Cyan
& $FrontendScript -Background
if ($LASTEXITCODE -ne 0) {
    Fail "Frontend gagal dijalankan. Periksa pesan di atas lalu jalankan scripts\stop-platform.ps1 bila perlu."
}

Write-Host "[INFO] Menjalankan pemeriksaan kesehatan platform..." -ForegroundColor Cyan
& $HealthScript
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Health check gagal. Periksa detail di atas, lalu jalankan scripts\stop-platform.ps1 untuk membersihkan proses." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "[OK] Platform lokal siap digunakan." -ForegroundColor Green
Write-Host "     Frontend : http://localhost:5173"
Write-Host "     Backend  : http://127.0.0.1:8001"
Write-Host "     API health: http://127.0.0.1:8001/api/health"
Write-Host "     Stop     : .\scripts\stop-platform.ps1"
Write-Host "     Log      : $Root\tmp\local\logs"
exit 0
