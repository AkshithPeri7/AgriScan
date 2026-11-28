<#
.SYNOPSIS
    Builds the React web bundle, syncs Capacitor assets, and compiles the Android debug APK using JDK 21.
.PARAMETER SkipWebBuild
    Skip Vite build + Capacitor sync if dist/ and android/ assets are already up to date.
#>
param(
    [switch]$SkipWebBuild
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$FrontendDir = Join-Path $RepoRoot "frontend"
$AndroidDir = Join-Path $FrontendDir "android"

function Get-JavaMajorVersion {
    param([string]$JavaExe)
    $prevEap = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        $out = & $JavaExe -version 2>&1 | Out-String
        if ($out -match 'version "(\d+)') {
            return [int]$Matches[1]
        }
    } catch {
    } finally {
        $ErrorActionPreference = $prevEap
    }
    return 0
}

function Resolve-Jdk21Home {
    if ($env:JAVA_HOME -and (Test-Path (Join-Path $env:JAVA_HOME "bin\java.exe"))) {
        $ver = Get-JavaMajorVersion (Join-Path $env:JAVA_HOME "bin\java.exe")
        if ($ver -eq 21) { return $env:JAVA_HOME }
    }

    $candidates = @(
        (Join-Path $env:USERPROFILE ".jdks\jbr-21*"),
        (Join-Path $env:USERPROFILE ".jdks\temurin-21*"),
        (Join-Path $env:USERPROFILE ".jdks\*21*"),
        "C:\Program Files\Eclipse Adoptium\jdk-21*",
        "C:\Program Files\Microsoft\jdk-21*",
        "C:\Program Files\Java\jdk-21*",
        "C:\Program Files\Android\Android Studio\jbr"
    )

    foreach ($pattern in $candidates) {
        $dirs = Get-Item -Path $pattern -ErrorAction SilentlyContinue | Sort-Object Name -Descending
        foreach ($dir in $dirs) {
            $javaExe = Join-Path $dir.FullName "bin\java.exe"
            if ((Test-Path $javaExe) -and ((Get-JavaMajorVersion $javaExe) -eq 21)) {
                return $dir.FullName
            }
        }
    }

    throw "JDK 21 not found. Capacitor 8 + Gradle 8.14.3 require JDK 21 (Java 25 fails with class file major version 69). Install Eclipse Temurin JDK 21 or set JAVA_HOME to JDK 21."
}

Write-Host "=== AgriScan Android Debug APK Build ===" -ForegroundColor Green

$Jdk21 = Resolve-Jdk21Home
$env:JAVA_HOME = $Jdk21
$env:PATH = "$(Join-Path $Jdk21 'bin');$env:PATH"
Write-Host "[OK] Using JDK 21: $Jdk21" -ForegroundColor Cyan

if (-not $SkipWebBuild) {
    if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
        throw "frontend\node_modules is missing. Run: npm install --prefix frontend"
    }
    Push-Location $FrontendDir
    try {
        Write-Host "[1/3] Building Vite production web bundle..." -ForegroundColor Cyan
        npm run build
        if ($LASTEXITCODE -ne 0) { throw "Vite build failed." }

        Write-Host "[2/3] Syncing web assets to Android Capacitor project..." -ForegroundColor Cyan
        npx cap sync android
        if ($LASTEXITCODE -ne 0) { throw "Capacitor Android sync failed." }
    } finally {
        Pop-Location
    }
}

Push-Location $AndroidDir
try {
    Write-Host "[3/3] Compiling Gradle debug APK..." -ForegroundColor Cyan
    .\gradlew.bat assembleDebug --no-daemon
    if ($LASTEXITCODE -ne 0) { throw "Gradle assembleDebug failed." }
} finally {
    Pop-Location
}

$ApkPath = Join-Path $AndroidDir "app\build\outputs\apk\debug\app-debug.apk"
if (-not (Test-Path $ApkPath)) {
    throw "Expected APK not found at $ApkPath"
}

$apkInfo = Get-Item $ApkPath
$sizeMb = [math]::Round($apkInfo.Length / 1MB, 2)
Write-Host "`n[SUCCESS] APK built: $($apkInfo.FullName) ($sizeMb MB, $($apkInfo.LastWriteTime))" -ForegroundColor Green
