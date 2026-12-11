@echo off
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found.
  echo Install Python 3.10+ and enable "Add Python to PATH", then try again.
  pause
  exit /b 1
)

python main.py
if errorlevel 1 (
  echo.
  echo Start failed. Try:
  echo   python -m pip install -r requirements.txt
  echo   python main.py
  pause
)
