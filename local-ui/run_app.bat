@echo off
title SBP Market Risk Engine - Streamlit UI

echo ======================================================================
echo    INICIANDO APLICACION STREAMLIT - SBP MARKET RISK ENGINE
echo ======================================================================
echo.

cd /d "%~dp0"
echo Directorio actual: %CD%
echo.

if exist "venv\Scripts\activate.bat" (
    echo [INFO] Activando entorno virtual local: venv
    call "venv\Scripts\activate.bat"
)
if exist ".venv\Scripts\activate.bat" (
    echo [INFO] Activando entorno virtual local: .venv
    call ".venv\Scripts\activate.bat"
)
if exist "..\venv\Scripts\activate.bat" (
    echo [INFO] Activando entorno virtual superior: ..\venv
    call "..\venv\Scripts\activate.bat"
)
if exist "..\.venv\Scripts\activate.bat" (
    echo [INFO] Activando entorno virtual superior: ..\.venv
    call "..\.venv\Scripts\activate.bat"
)

echo.
echo [INFO] Configurando PYTHONPATH local...
set "PYTHONPATH=%~dp0..\local-dev;%~dp0;%PYTHONPATH%"

echo Iniciando servidor Streamlit...
echo Presiona Ctrl+C para detener el servidor.
echo.

python -m streamlit run app.py --server.port=8501 --browser.gatherUsageStats=false

if errorlevel 1 (
    echo.
    echo ======================================================================
    echo [ERROR] Ocurrio un error al ejecutar la aplicacion.
    echo.
    echo Asegurate de tener instaladas las dependencias:
    echo    pip install streamlit pandas numpy openpyxl
    echo ======================================================================
)

echo.
echo [PROCESO DETENIDO]
pause
