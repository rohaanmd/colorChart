@echo off
REM Build Colour Chart Studio executable using PyInstaller
REM Requires: pip install pyinstaller (will install if missing)

set "VENV_PYTHON=%~dp0.venv\Scripts\python.exe"
set "VENV_PIP=%~dp0.venv\Scripts\pip.exe"

if exist "%VENV_PYTHON%" (
    set "PYTHON=%VENV_PYTHON%"
    set "PIP=%VENV_PIP%"
    echo Using virtual environment Python
) else (
    set "PYTHON=python"
    set "PIP=pip"
    echo Using system Python
)

REM Check if PyInstaller is installed
%PIP% show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo Installing PyInstaller...
    %PIP% install pyinstaller
    if errorlevel 1 (
        echo Failed to install PyInstaller. Check your internet connection and try again.
        pause
        exit /b 1
    )
)

echo Building executable (this may take a few minutes)...
%PYTHON% -m PyInstaller --onefile --windowed --name "ColourChartStudio" index.py

if errorlevel 1 (
    echo Build failed. Check the output above for errors.
    pause
    exit /b 1
)

echo.
echo Build successful!
echo The executable is located at: %~dp0dist\ColourChartStudio.exe
echo.
echo You can copy this .exe file to any Windows computer and run it directly.
echo (No Python installation required on the target machine.)
pause