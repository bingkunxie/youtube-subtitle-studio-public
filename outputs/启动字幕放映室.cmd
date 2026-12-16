@echo off
setlocal
cd /d "%~dp0..\work"
if not exist "venv\Scripts\pythonw.exe" goto missing
if not exist "bin\llama-server.exe" goto missing
if not exist "models\9b.gguf" goto missing
if not exist "models\whisper\model.bin" goto missing
start "" "venv\Scripts\pythonw.exe" -X utf8 "studio.py"
exit /b 0
:missing
echo Keep outputs and work together and run the installer first. See README.md.
pause
exit /b 1
