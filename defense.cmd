@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"

if not exist ".venv\Scripts\python.exe" (
  echo LIGTAS-AI is not set up yet. Run setup.cmd --dense first.
  exit /b 1
)

if not exist "defense-config.cmd" (
  echo Defense configuration is missing.
  echo Copy defense-config.cmd.example to defense-config.cmd and enter the frozen corpus version.
  exit /b 1
)

call "defense-config.cmd"
if errorlevel 1 exit /b 1
set "LIGTAS_STRICT_RESEARCH=1"

echo [1/2] Running defense preflight...
".venv\Scripts\python.exe" -m ligtas_ai defense-check
if errorlevel 1 exit /b 1

echo [2/2] Starting the verified defense build at http://127.0.0.1:8000
echo Press Ctrl+C to stop it.
".venv\Scripts\python.exe" -m ligtas_ai serve --host 127.0.0.1 --port 8000
