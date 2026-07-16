@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHONUTF8=1"

echo [LIGTAS-AI] Preparing a lightweight local environment...
where py >nul 2>nul
if not errorlevel 1 (
  py -3.14 -c "import sys" >nul 2>nul
  if not errorlevel 1 (
    set "PY_LAUNCHER=py -3.14"
  ) else (
    set "PY_LAUNCHER=py -3"
  )
) else (
  where python >nul 2>nul
  if errorlevel 1 (
    echo ERROR: Python 3.11 or newer was not found.
    echo Install Python, then run setup.cmd again.
    exit /b 1
  )
  set "PY_LAUNCHER=python"
)

if not exist ".venv\Scripts\python.exe" (
  echo [1/4] Creating .venv...
  %PY_LAUNCHER% -m venv .venv
  if errorlevel 1 exit /b 1
) else (
  echo [1/4] Reusing .venv.
)

set "VENV_PY=.venv\Scripts\python.exe"
echo [2/4] Installing only the core, test, and lightweight PDF dependencies...
"%VENV_PY%" -m pip install --disable-pip-version-check -r requirements-dev.txt -r requirements-ingest.txt
if errorlevel 1 exit /b 1
"%VENV_PY%" -m pip install --disable-pip-version-check --no-deps -e .
if errorlevel 1 exit /b 1

if /I "%~1"=="--dense" (
  echo [3/4] Installing optional ONNX runtime support and the quantized dense model...
  "%VENV_PY%" -m pip install --disable-pip-version-check -r requirements-onnx.txt
  if errorlevel 1 exit /b 1
  if not exist "tools\download_dense_model.py" (
    echo ERROR: tools\download_dense_model.py is missing.
    exit /b 1
  )
  "%VENV_PY%" "tools\download_dense_model.py"
  if errorlevel 1 exit /b 1
  set "LIGTAS_MODEL_DIR=%CD%\data\models\multilingual-e5-small"
) else (
  echo [3/4] Skipping the optional dense model. The deterministic offline fallback is ready.
  echo       Run setup.cmd --dense later to download the pinned ONNX model.
)

echo [4/4] Building the local search index...
"%VENV_PY%" -m ligtas_ai index
if errorlevel 1 exit /b 1

echo.
echo Setup complete. Run run.cmd to open LIGTAS-AI at http://127.0.0.1:8000
exit /b 0
