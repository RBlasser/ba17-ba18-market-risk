@echo off
title SBP Market Risk Engine - Streamlit Launcher
cd /d "%~dp0"
set "PYTHONPATH=%~dp0local-dev;%~dp0local-ui;%PYTHONPATH%"
cd /d "%~dp0local-ui"
call run_app.bat
