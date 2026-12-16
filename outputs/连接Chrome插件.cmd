@echo off
setlocal
cd /d "%~dp0..\work"
if not exist "venv\Scripts\python.exe" (
  echo Run the installer first.
  pause
  exit /b 1
)
"venv\Scripts\python.exe" -X utf8 register_bridge.py
pause
