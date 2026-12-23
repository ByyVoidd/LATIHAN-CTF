[CmdletBinding()]
param(
    [switch]$Quick,
    [switch]$RequireDocker,
    [string]$BackendUrl = 'http://127.0.0.1:8000',
    [string]$FrontendUrl = 'http://127.0.0.1:5173'
)

$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Python = Join-Path $Root '.venv\Scripts\python.exe'
$HealthCheck = Join-Path $PSScriptRoot 'health_check.py'

function Fail([string]$Message) {
    Write-Host "[ERROR] $Message" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    Fail "Virtual environment tidak ditemukan: $Python. Jalankan: py -3.12 -m venv .venv lalu install backend[dev]."
}
if (-not (Test-Path -LiteralPath $HealthCheck -PathType Leaf)) {
    Fail "Script health_check.py tidak ditemukan: $HealthCheck"
}

$arguments = @($HealthCheck, '--backend-url', $BackendUrl, '--frontend-url', $FrontendUrl)
if (-not $Quick) {
    $arguments += '--deep'
}
if ($RequireDocker) {
    $arguments += '--require-docker'
}

Push-Location -LiteralPath $Root
try {
    & $Python @arguments
    $code = $LASTEXITCODE
}
finally {
    Pop-Location
}
exit $code
