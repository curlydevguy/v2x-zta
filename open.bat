@echo off
setlocal
title IIT Roorkee V2X Zero Trust Digital Twin

echo ============================================================
echo   IIT ROORKEE V2X ZERO TRUST - UNIFIED DIGITAL TWIN
echo ============================================================
echo.
echo Launching cross-platform Digital Twin server and 3D Visualizer...
echo.

where python >nul 2>nul
if %errorlevel% neq 0 (
    where py >nul 2>nul
    if %errorlevel% neq 0 (
        echo [ERROR] Python is not installed or not found in system PATH.
        echo Please download and install Python 3.8+ from https://www.python.org/
        echo Make sure to check "Add Python to PATH" during installation.
        echo.
        pause
        exit /b 1
    ) else (
        py run_digital_twin.py %*
        goto :done
    )
)

python run_digital_twin.py %*

:done
if %errorlevel% neq 0 (
    echo.
    echo Server process exited with code %errorlevel%.
    pause
)
endlocal
