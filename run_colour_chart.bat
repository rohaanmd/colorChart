@echo off
REM Run Colour Chart Studio using the virtual environment's Python
REM If virtual environment doesn't exist, fall back to system Python

set "VENV_PYTHON=%~dp0.venv\Scripts\python.exe"
if exist "%VENV_PYTHON%" (
    "%VENV_PYTHON%" index.py
) else (
    python index.py
)
pause