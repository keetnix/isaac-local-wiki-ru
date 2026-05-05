$ErrorActionPreference = "Stop"

$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $Root

function Require-Command {
    param(
        [string]$Name,
        [string]$InstallHint
    )

    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "$Name was not found. $InstallHint"
    }
}

Require-Command "node" "Install Node.js LTS from https://nodejs.org/"
Require-Command "cargo" "Install Rust via: winget install Rustlang.Rustup"
Require-Command "rustc" "Install Rust via: winget install Rustlang.Rustup"

$NpmCommand = Get-Command "npm.cmd" -ErrorAction SilentlyContinue
if (-not $NpmCommand) {
    $NpmCommand = Get-Command "npm" -ErrorAction SilentlyContinue
}
if (-not $NpmCommand) {
    throw "npm was not found. Install Node.js LTS with npm enabled."
}

if (-not (Get-Command "link.exe" -ErrorAction SilentlyContinue)) {
    Write-Warning "link.exe was not found in this PowerShell session."
    Write-Warning "If the build fails, install Visual Studio Build Tools 2022 with 'Desktop development with C++'."
    Write-Warning "Then run build_tauri.bat from 'Developer PowerShell for VS 2022'."
}

Write-Host "Installing npm dependencies..."
& $NpmCommand.Source install
if ($LASTEXITCODE -ne 0) {
    throw "npm install failed with exit code $LASTEXITCODE"
}

Write-Host ""
Write-Host "Building Tauri release..."
& $NpmCommand.Source run tauri:build
if ($LASTEXITCODE -ne 0) {
    throw "tauri build failed with exit code $LASTEXITCODE"
}

$ReleaseData = Join-Path $Root "src-tauri\target\release\data"
if (Test-Path $ReleaseData) {
    Remove-Item -Recurse -Force $ReleaseData
}
Copy-Item -Recurse -Force (Join-Path $Root "data") $ReleaseData

$DistRoot = Join-Path $Root "dist\IsaacLocalWikiRU-Tauri"
if (Test-Path $DistRoot) {
    Remove-Item -Recurse -Force $DistRoot
}
New-Item -ItemType Directory -Force $DistRoot | Out-Null

$ReleaseExe = Join-Path $Root "src-tauri\target\release\isaac-local-wiki-ru.exe"
if (Test-Path $ReleaseExe) {
    Copy-Item -Force $ReleaseExe (Join-Path $DistRoot "IsaacLocalWikiRU.exe")
}
Copy-Item -Recurse -Force (Join-Path $Root "data") (Join-Path $DistRoot "data")

Write-Host ""
Write-Host "Build complete. Useful outputs:"
Write-Host "  src-tauri\target\release\isaac-local-wiki-ru.exe"
Write-Host "  src-tauri\target\release\bundle\"
Write-Host ""
Write-Host "Copied local database to:"
Write-Host "  src-tauri\target\release\data"
Write-Host ""
Write-Host "Clean portable app folder:"
Write-Host "  dist\IsaacLocalWikiRU-Tauri"
