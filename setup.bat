@echo off
setlocal
powershell.exe -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
if errorlevel 1 (
    echo Setup failed.
    pause
    exit /b 1
)
