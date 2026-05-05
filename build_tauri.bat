@echo off
setlocal

cd /d "%~dp0"

if not exist "%~dp0package.json" (
    echo package.json was not found.
    echo Run this file from the project root folder.
    echo.
    pause
    exit /b 1
)

echo Building Isaac Local Wiki RU with Tauri...
echo.

powershell -ExecutionPolicy Bypass -File "%~dp0scripts\build_tauri.ps1"
if errorlevel 1 (
    echo.
    echo Tauri build failed.
    echo Check the exact error message above.
    pause
    exit /b 1
)

echo.
echo Tauri build finished.
echo Release output is under:
echo   %~dp0src-tauri\target\release
echo.

if exist "%~dp0src-tauri\target\release\bundle" (
    start "" "%~dp0src-tauri\target\release\bundle"
) else (
    start "" "%~dp0src-tauri\target\release"
)

pause
