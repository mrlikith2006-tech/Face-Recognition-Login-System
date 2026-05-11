@echo off
setlocal
set PROJECT_ROOT=%~dp0
if not exist "%PROJECT_ROOT%.venv\Scripts\python.exe" (
    echo Virtual environment not found. Run setup.bat first.
    pause
    exit /b 1
)
if exist "%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\tcl\tcl8.6" (
    set "TCL_LIBRARY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\tcl\tcl8.6"
    set "TK_LIBRARY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\tcl\tk8.6"
)
"%PROJECT_ROOT%.venv\Scripts\python.exe" "%PROJECT_ROOT%main.py"
