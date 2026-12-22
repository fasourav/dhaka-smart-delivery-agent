@echo off
REM ------------------------------------------------------------
REM Owner: Taha (Part 1 - Map, Search, Routing & Launching)
REM File: start_demo.bat - Windows one-click demo launcher
REM ------------------------------------------------------------
setlocal EnableExtensions
cd /d "%~dp0"

echo Dhaka Smart Delivery Agent
echo.

set "PYTHON_EXE="
call :find_python py -3
if not defined PYTHON_EXE call :find_python python
if not defined PYTHON_EXE call :find_python python3

if not defined PYTHON_EXE (
    if exist ".venv\Scripts\python.exe" (
        ".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info[:2] >= (3, 12) else 1)" >nul 2>&1
        if not errorlevel 1 set "PYTHON_EXE=.venv\Scripts\python.exe"
    )
)

if not defined PYTHON_EXE (
    echo Python 3.12 or newer was not found.
    echo.
    echo Install Python 3.12, 3.13, or 3.14 from https://www.python.org/downloads/
    echo During setup, tick "Add python.exe to PATH".
    echo Then double-click start_demo.bat again.
    echo.
    pause
    exit /b 1
)

echo Using %PYTHON_EXE%
echo.

if not exist ".venv\Scripts\python.exe" (
    echo Creating a virtual environment in .venv ...
    "%PYTHON_EXE%" -m venv .venv
    if errorlevel 1 (
        echo Could not create the virtual environment.
        pause
        exit /b 1
    )
)

set "VENV_PY=.venv\Scripts\python.exe"
if not exist "%VENV_PY%" (
    echo The virtual environment is missing python.exe.
    pause
    exit /b 1
)

set "MARKER=.venv\.requirements.sha256"
set "NEED_INSTALL=1"
if exist "%MARKER%" (
    "%VENV_PY%" -c "import hashlib, pathlib, sys; current = hashlib.sha256(pathlib.Path('requirements.txt').read_bytes()).hexdigest(); saved = pathlib.Path(r'.venv/.requirements.sha256').read_text(encoding='utf-8').strip(); raise SystemExit(0 if current == saved else 1)"
    if not errorlevel 1 set "NEED_INSTALL=0"
)

if "%NEED_INSTALL%"=="1" (
    echo Installing packages from requirements.txt. This is needed on the first run
    echo and whenever requirements.txt changes.
    echo.
    "%VENV_PY%" -m pip install --upgrade pip
    if errorlevel 1 (
        echo pip could not be upgraded.
        pause
        exit /b 1
    )
    "%VENV_PY%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Package installation failed. Read the messages above.
        pause
        exit /b 1
    )
    "%VENV_PY%" -c "import hashlib, pathlib; pathlib.Path(r'.venv/.requirements.sha256').write_text(hashlib.sha256(pathlib.Path('requirements.txt').read_bytes()).hexdigest() + '\n', encoding='utf-8')"
    if errorlevel 1 (
        echo Could not write the requirements marker.
        pause
        exit /b 1
    )
    echo.
    echo Packages are ready.
    echo.
) else (
    echo Packages are already installed. Skipping setup.
    echo.
)

echo Launching the demo. Close the app window to stop Streamlit.
echo.
"%VENV_PY%" scripts\launch_demo.py
set "EXITCODE=%ERRORLEVEL%"
if not "%EXITCODE%"=="0" (
    echo.
    echo The demo launcher stopped with an error.
    pause
)
exit /b %EXITCODE%

:find_python
%* -c "import sys; raise SystemExit(0 if sys.version_info[:2] >= (3, 12) else 1)" >nul 2>&1
if errorlevel 1 exit /b 0
for /f "delims=" %%I in ('%* -c "import sys; print(sys.executable)" 2^>nul') do set "PYTHON_EXE=%%I"
exit /b 0
