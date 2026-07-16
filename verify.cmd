@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"

if not exist ".venv\Scripts\python.exe" (
  echo LIGTAS-AI is not set up yet. Run setup.cmd first.
  exit /b 1
)

echo [1/3] Validating the source register and locked benchmark...
".venv\Scripts\python.exe" scripts\validate_manifest.py
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" scripts\validate_benchmark.py
if errorlevel 1 exit /b 1

echo [2/3] Running the complete automated test suite...
".venv\Scripts\python.exe" -m pytest
if errorlevel 1 exit /b 1

echo [3/3] Checking corpus, index, and offline readiness...
".venv\Scripts\python.exe" -m ligtas_ai index
if errorlevel 1 exit /b 1

echo Verification passed.
exit /b 0
