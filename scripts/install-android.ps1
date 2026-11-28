<#
.SYNOPSIS
    Installs the built AgriScan Android debug APK onto a connected phone and sets up ADB reverse port forwarding.
.PARAMETER ApkPath
    Optional custom APK path (defaults to frontend\android\app\build\outputs\apk\debug\app-debug.apk).
.PARAMETER Launch
    Launch org.agriscan.app automatically after installation.
#>
param(
    [string]$ApkPath = "",
    [switch]$Launch
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
if (-not $ApkPath) {
    $ApkPath = Join-Path $RepoRoot "frontend\android\app\build\outputs\apk\debug\app-debug.apk"
}

if (-not (Test-Path $ApkPath)) {
    throw "APK not found at $ApkPath. Run .\scripts\build-android.ps1 first."
}

$cmd = Get-Command adb -ErrorAction SilentlyContinue
$AdbExe = if ($cmd) { $cmd.Source } else { Join-Path $env:LOCALAPPDATA "Android\Sdk\platform-tools\adb.exe" }
if (-not (Test-Path $AdbExe)) {
    throw "adb.exe not found. Install Android Platform-Tools or add it to PATH."
}

Write-Host "=== AgriScan Android Installer ===" -ForegroundColor Green
$devices = & $AdbExe devices
$connected = $devices | Where-Object { $_ -match "\tdevice$" }
if (-not $connected) {
    Write-Host $devices
    throw "No authorized Android device connected over ADB."
}

Write-Host "[1/2] Installing APK: $ApkPath" -ForegroundColor Cyan
& $AdbExe install -r $ApkPath
if ($LASTEXITCODE -ne 0) { throw "adb install failed." }

Write-Host "[2/2] Configuring USB backend port forwarding (tcp:8000)..." -ForegroundColor Cyan
& $AdbExe reverse tcp:8000 tcp:8000 | Out-Null

if ($Launch) {
    Write-Host "[LAUNCH] Starting org.agriscan.app/.MainActivity..." -ForegroundColor Green
    & $AdbExe shell am start -n "org.agriscan.app/.MainActivity"
}

Write-Host "[DONE] AgriScan installed cleanly." -ForegroundColor Green
