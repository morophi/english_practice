@echo off
setlocal
cd /d "%~dp0"

echo English Blank Practice - Windows setup
echo.
echo This setup saves your Claude API key to a local .env file.
echo Your API key is not sent to the program maker.
echo.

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
  echo After installing Python, run install_windows.bat again.
  pause
  exit /b 1
)

%PYTHON_CMD% --version
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_env.ps1"
if %errorlevel% neq 0 (
  echo Setup did not complete.
  echo.
  echo If you closed the API key prompt or entered an empty key,
  echo run install_windows.bat again and paste your Anthropic Claude API key.
  pause
  exit /b 1
)

echo.
echo Setup complete.
echo Next step: double-click run_windows.bat to start the program.
pause
