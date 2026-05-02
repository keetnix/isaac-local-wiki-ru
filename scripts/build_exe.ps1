param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"

$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $Root

$DistRoot = Join-Path $Root "dist"
$BuildRoot = Join-Path $Root "build"

& $Python -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --name "IsaacLocalWikiRU" `
    --distpath $DistRoot `
    --workpath $BuildRoot `
    --specpath $Root `
    --add-data "scripts;scripts" `
    "src\app.py"

$DistData = Join-Path $Root "dist\IsaacLocalWikiRU\data"
if (Test-Path $DistData) {
    Remove-Item -Recurse -Force $DistData
}
Copy-Item -Recurse -Force (Join-Path $Root "data") $DistData

if (Test-Path $BuildRoot) {
    Remove-Item -Recurse -Force $BuildRoot
}

Write-Host ""
Write-Host "Build complete:"
Write-Host "  dist\IsaacLocalWikiRU\IsaacLocalWikiRU.exe"
Write-Host ""
Write-Host "Run only the exe from dist. The build folder is temporary and is removed after packaging."
