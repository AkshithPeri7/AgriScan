<#
.SYNOPSIS
    Starts the AgriScan React + Vite frontend dev server on port 5173.
.PARAMETER Port
    Vite dev server port (default: 5173).
#>
param(
    [int]$Port = 5173
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$FrontendDir = Join-Path $RepoRoot "frontend"

Write-Host "=== AgriScan Web Frontend (Vite) ===" -ForegroundColor Green

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "npm not found on PATH. Install Node.js 18+ (20+ recommended)."
}

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "[INFO] frontend\node_modules missing. Installing dependencies..." -ForegroundColor Yellow
    npm install --prefix $FrontendDir
}

Write-Host "[START] Launching Vite at http://localhost:$Port (proxies /api -> http://127.0.0.1:8000)" -ForegroundColor Green
Push-Location $FrontendDir
try {
    npm run dev -- --host --port $Port
} finally {
    Pop-Location
}
