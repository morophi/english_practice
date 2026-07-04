@echo off
setlocal
cd /d "%~dp0"

if not exist ".env" (
  echo [Setup is required]
  echo Claude API key settings were not found.
  echo install_windows.bat will run first so you can enter your API key.
  echo.
  call "%~dp0install_windows.bat"
  if %errorlevel% neq 0 exit /b %errorlevel%
)

where py >nul 2>nul
if not errorlevel 1 (
  py -3 --version >nul 2>nul
  if not errorlevel 1 (
    set "PYTHON_CMD=py -3"
  )
)

if not defined PYTHON_CMD (
  where python >nul 2>nul
  if not errorlevel 1 (
    set "PYTHON_CMD=python"
  )
)

if not defined PYTHON_CMD (
  echo [Python is required]
  echo Python was not found on this computer.
  echo.
  echo Please install Python 3.9 or newer:
  echo https://www.python.org/downloads/windows/
  echo.
  echo Important: during installation, enable "Add python.exe to PATH".
  echo After installing Python, run run_windows.bat again.
  pause
  exit /b 1
)

echo Starting English Blank Practice...
echo.
echo If the browser does not open automatically, open this address yourself:
echo http://127.0.0.1:8787
echo.
start "" "http://127.0.0.1:8787"
%PYTHON_CMD% server.py
echo.
echo The server has stopped.
echo To use the program again, run run_windows.bat.
pause
