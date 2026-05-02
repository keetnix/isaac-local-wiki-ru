@echo off
setlocal

cd /d "%~dp0"

where python >nul 2>nul
if not errorlevel 1 (
    python "%~dp0src\app.py"
    if errorlevel 1 pause
    exit /b %errorlevel%
)

py -3 --version >nul 2>nul
if not errorlevel 1 (
    py -3 "%~dp0src\app.py"
    if errorlevel 1 pause
    exit /b %errorlevel%
)

set "BUNDLED_PY=C:\Users\sacre\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
set "TCL_LIBRARY=C:\Users\sacre\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\tcl\tcl8.6"
set "TK_LIBRARY=C:\Users\sacre\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\tcl\tk8.6"

if exist "%BUNDLED_PY%" (
    "%BUNDLED_PY%" "%~dp0src\app.py"
    if errorlevel 1 (
        echo.
        echo App failed to start with bundled Python.
        echo If the error mentions Tcl/Tk, install Python from python.org and run this file again.
        pause
    )
    exit /b %errorlevel%
)

echo Python not found.
echo Install Python from https://www.python.org/downloads/ and run this file again.
pause
exit /b 1
