@echo off
setlocal EnableDelayedExpansion
set "SCRIPT_DIR=%~dp0"

echo.
echo ============================================================
echo  Fh_Report --^> Foothold plugin of DCSServerBot
echo ============================================================
echo.

set "DCSSB_PATH="
for %%P in (
    "C:\DCSServerBot"
    "D:\DCSServerBot"
    "E:\DCSServerBot"
    "L:\DCSServerBot"
    "%USERPROFILE%\DCSServerBot"
    "%USERPROFILE%\Documents\DCSServerBot"
) do (
    if exist "%%~P\config\main.yaml" if "!DCSSB_PATH!"=="" set "DCSSB_PATH=%%~P"
)
if not "!DCSSB_PATH!"=="" (
    echo Detected DCSServerBot at: !DCSSB_PATH!
    set /p CONFIRM="Is this correct? (Y/N): "
    if /i "!CONFIRM!"=="N" set "DCSSB_PATH="
)
if "!DCSSB_PATH!"=="" set /p DCSSB_PATH="Enter the full path to your DCSServerBot installation: "

set "PYTHON_EXE="
if exist "%USERPROFILE%\.dcssb\Scripts\python.exe" set "PYTHON_EXE=%USERPROFILE%\.dcssb\Scripts\python.exe"
if "!PYTHON_EXE!"=="" for /d %%D in ("%USERPROFILE%\.dcssb-*") do if exist "%%~D\Scripts\python.exe" set "PYTHON_EXE=%%~D\Scripts\python.exe"
if "!PYTHON_EXE!"=="" (
    where python >nul 2>&1 && set "PYTHON_EXE=python"
)
if "!PYTHON_EXE!"=="" (
    echo ERROR: Python not found.
    pause
    exit /b 1
)

"!PYTHON_EXE!" "%SCRIPT_DIR%migrate_to_foothold.py" "!DCSSB_PATH!"
echo.
pause
