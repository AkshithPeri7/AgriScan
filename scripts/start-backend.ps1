<#
.SYNOPSIS
    Starts the AgriScan FastAPI backend server (uvicorn) on port 8000.
.PARAMETER Port
    Listening port for FastAPI (default: 8000).
.PARAMETER Reload
    Enable uvicorn --reload for development.
#>
param(
    [int]$Port = 8000,
    [switch]$Reload
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $RepoRoot "backend"
$VenvPython = Join-Path $BackendDir "venv\Scripts\python.exe"

Write-Host "=== AgriScan Backend Server ===" -ForegroundColor Green

# 1. Check Ollama local vision runtime (optional pre-flight notice)
try {
    $tags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 2
    $models = ($tags.models | ForEach-Object { $_.name }) -join ", "
    if ($models -match "gemma3:4b") {
        Write-Host "[OK] Ollama reachable with gemma3:4b ($models)" -ForegroundColor Green
    } else {
        Write-Host "[WARN] Ollama is running, but gemma3:4b was not listed. Run: ollama pull gemma3:4b" -ForegroundColor Yellow
    }
} catch {
    Write-Host "[INFO] Ollama is not reachable at http://127.0.0.1:11434. Start Ollama or run: ollama pull gemma3:4b" -ForegroundColor Yellow
}

# 2. Choose Python interpreter (backend\venv first)
if (Test-Path $VenvPython) {
    $PythonExe = $VenvPython
    Write-Host "[OK] Using backend virtual environment: $PythonExe" -ForegroundColor Cyan
} else {
    $PythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if (-not $PythonCmd) {
        throw "Python interpreter not found. Create backend\venv and install backend\requirements.txt first."
    }
    $PythonExe = $PythonCmd.Source
    Write-Host "[WARN] backend\venv not found; using global Python: $PythonExe" -ForegroundColor Yellow
}

if (-not (Test-Path (Join-Path $BackendDir ".env")) -and (Test-Path (Join-Path $BackendDir ".env.example"))) {
    Write-Host "[INFO] backend\.env not found; runtime will use config defaults (or copy backend\.env.example)." -ForegroundColor Yellow
}

Write-Host "[START] Launching FastAPI at http://0.0.0.0:$Port (docs: http://127.0.0.1:$Port/docs)" -ForegroundColor Green
Push-Location $BackendDir
try {
    $uvicornArgs = @("-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "$Port")
    if ($Reload) {
        $uvicornArgs += "--reload"
    }
    & $PythonExe @uvicornArgs
} finally {
    Pop-Location
}
