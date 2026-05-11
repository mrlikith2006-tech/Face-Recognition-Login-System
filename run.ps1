$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Virtual environment not found. Run .\setup.ps1 first."
}

$BundledTcl = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\tcl"
if (Test-Path $BundledTcl) {
    $env:TCL_LIBRARY = Join-Path $BundledTcl "tcl8.6"
    $env:TK_LIBRARY = Join-Path $BundledTcl "tk8.6"
}

& $Python (Join-Path $ProjectRoot "main.py")
