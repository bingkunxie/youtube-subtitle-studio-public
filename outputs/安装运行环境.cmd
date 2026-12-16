@echo off
setlocal
cd /d "%~dp0..\work"
where uv >nul 2>nul || (echo Install uv first. See README.md. & pause & exit /b 1)
where node >nul 2>nul || (echo Install Node.js first. See README.md. & pause & exit /b 1)
if not exist "venv\Scripts\python.exe" (
  uv venv --python 3.12 venv
  if errorlevel 1 goto failed
)
uv pip install --python venv\Scripts\python.exe -r requirements.txt
if errorlevel 1 goto failed
venv\Scripts\python.exe -X utf8 setup.py
if errorlevel 1 goto failed
echo Installation complete. Use the launcher in outputs.
pause
exit /b 0
:failed
echo Installation failed. Check the message above and retry.
pause
exit /b 1
