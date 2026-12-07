@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
py -3 -c "import sys;sys.exit(sys.version_info < (3,9))" >nul 2>nul
if errorlevel 1 (
    python -c "import sys;sys.exit(sys.version_info < (3,9))" >nul 2>nul
    if errorlevel 1 (
        echo Python 3.9 or later is required. https://www.python.org/downloads/
        pause
        exit /b 1
    )
    set "PYTHON_CMD=python"
) else (
    set "PYTHON_CMD=py -3"
)
if not exist ".venv\Scripts\python.exe" (
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import lz4.frame,zstandard,PIL" >nul 2>nul
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" serve.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo Workbench launch failed. See the Python error above.
pause
exit /b 1
