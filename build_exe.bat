@echo off
setlocal

cd /d "%~dp0"

set "PYTHON_CMD="

where python >nul 2>nul
if not errorlevel 1 (
    set "PYTHON_CMD=python"
)

if not defined PYTHON_CMD (
    where py >nul 2>nul
    if not errorlevel 1 (
        set "PYTHON_CMD=py"
    )
)

if not defined PYTHON_CMD (
    echo Python not found.
    echo Install Python from https://www.python.org/downloads/ and run this file again.
    echo.
    pause
    exit /b 1
)

if not exist "%~dp0requirements-build.txt" (
    echo requirements-build.txt was not found.
    echo Run this file from the project root folder.
    echo.
    pause
    exit /b 1
)

echo Installing build dependencies...
%PYTHON_CMD% -m pip install -r "%~dp0requirements-build.txt"
if errorlevel 1 (
    echo.
    echo Failed to install build dependencies.
    pause
    exit /b 1
)

echo.
echo Building IsaacLocalWikiRU.exe...
powershell -ExecutionPolicy Bypass -File "%~dp0scripts\build_exe.ps1" -Python "%PYTHON_CMD%"
if errorlevel 1 (
    echo.
    echo Build failed.
    pause
    exit /b 1
)

echo.
echo Build finished.
echo App folder:
echo   %~dp0dist\IsaacLocalWikiRU
echo.

start "" "%~dp0dist\IsaacLocalWikiRU"
pause
