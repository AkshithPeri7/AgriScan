<#
.SYNOPSIS
    Forwards Android USB ADB ports so the AgriScan APK talks cleanly to the local FastAPI backend.
.PARAMETER BackendPort
    FastAPI backend port on this machine (default: 8000).
.PARAMETER IncludeVite
    Also forward Vite dev port 5173 over ADB reverse.
#>
param(
    [int]$BackendPort = 8000,
    [switch]$IncludeVite
)

$ErrorActionPreference = "Stop"

function Resolve-Adb {
    $cmd = Get-Command adb -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $sdkAdb = Join-Path $env:LOCALAPPDATA "Android\Sdk\platform-tools\adb.exe"
    if (Test-Path $sdkAdb) { return $sdkAdb }
    throw "adb.exe not found in PATH or %LOCALAPPDATA%\Android\Sdk\platform-tools. Install Android Platform-Tools."
}

$AdbExe = Resolve-Adb
Write-Host "=== AgriScan ADB USB Bridge ===" -ForegroundColor Green
Write-Host "[OK] Using ADB: $AdbExe" -ForegroundColor Cyan

$devices = & $AdbExe devices
$connected = $devices | Where-Object { $_ -match "\tdevice$" }
if (-not $connected) {
    Write-Host $devices
    throw "No authorized Android device detected. Connect USB cable, enable USB Debugging, and tap Allow on your phone."
}

& $AdbExe reverse "tcp:$BackendPort" "tcp:$BackendPort" | Out-Null
Write-Host "[OK] Reversed tcp:$BackendPort -> tcp:$BackendPort (Phone http://127.0.0.1:$BackendPort/api -> Laptop FastAPI)" -ForegroundColor Green

if ($IncludeVite) {
    & $AdbExe reverse tcp:5173 tcp:5173 | Out-Null
    Write-Host "[OK] Reversed tcp:5173 -> tcp:5173 (Vite dev port)" -ForegroundColor Green
}

Write-Host "`nActive ADB port forwards:" -ForegroundColor Cyan
& $AdbExe reverse --list

Write-Host "`nIn the AgriScan Android app: default USB reverse target is http://127.0.0.1:$BackendPort/api (no custom Wi-Fi IP needed)." -ForegroundColor Gray
