@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"

if not exist ".venv\Scripts\python.exe" (
  echo LIGTAS-AI is not set up yet. Run setup.cmd first.
  exit /b 1
)

".venv\Scripts\python.exe" scripts\record_verification.py running source_register

echo [1/3] Validating the source register and locked benchmark...
".venv\Scripts\python.exe" scripts\validate_manifest.py
if errorlevel 1 goto :fail_source
".venv\Scripts\python.exe" scripts\record_verification.py running benchmark
".venv\Scripts\python.exe" scripts\validate_benchmark.py
if errorlevel 1 goto :fail_benchmark

echo [2/3] Running the complete automated test suite...
".venv\Scripts\python.exe" scripts\record_verification.py running tests
if not exist "qa" mkdir "qa"
".venv\Scripts\python.exe" -m pytest --junitxml=qa\pytest-junit.xml
if errorlevel 1 goto :fail_tests

echo [3/3] Checking corpus, index, and offline readiness...
".venv\Scripts\python.exe" scripts\record_verification.py running index
".venv\Scripts\python.exe" -m ligtas_ai index
if errorlevel 1 goto :fail_index

".venv\Scripts\python.exe" scripts\record_verification.py passed complete
echo Verification passed.
exit /b 0

:fail_source
".venv\Scripts\python.exe" scripts\record_verification.py failed source_register
exit /b 1

:fail_benchmark
".venv\Scripts\python.exe" scripts\record_verification.py failed benchmark
exit /b 1

:fail_tests
".venv\Scripts\python.exe" scripts\record_verification.py failed tests
exit /b 1

:fail_index
".venv\Scripts\python.exe" scripts\record_verification.py failed index
exit /b 1
