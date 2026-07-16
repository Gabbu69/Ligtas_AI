@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"

if not exist ".venv\Scripts\python.exe" (
  echo LIGTAS-AI is not set up yet. Run setup.cmd first.
  exit /b 1
)

echo Starting LIGTAS-AI locally at http://127.0.0.1:8000
echo Press Ctrl+C to stop it.
".venv\Scripts\python.exe" -m ligtas_ai serve --host 127.0.0.1 --port 8000

