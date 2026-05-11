$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$Uv = Join-Path $env:USERPROFILE ".local\bin\uv.exe"
$TempRoot = Join-Path $ProjectRoot ".tmp-pip"

New-Item -ItemType Directory -Force -Path $TempRoot | Out-Null
$env:TEMP = $TempRoot
$env:TMP = $TempRoot
$env:PIP_CACHE_DIR = Join-Path $TempRoot "pip-cache"
$env:UV_CACHE_DIR = Join-Path $TempRoot "uv-cache"

if (-not (Test-Path $Python)) {
    $BundledPython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
    if (-not (Test-Path $BundledPython)) {
        throw "Python was not found. Install Python 3.10+ or run this project inside Codex Desktop."
    }
    & $BundledPython -m venv (Join-Path $ProjectRoot ".venv")
}

if (Test-Path $Uv) {
    & $Uv pip install --python $Python -r (Join-Path $ProjectRoot "requirements.txt")
} else {
    & $Python -m pip install -r (Join-Path $ProjectRoot "requirements.txt")
}

& $Python -m unittest discover -s (Join-Path $ProjectRoot "tests")
Write-Host "Setup complete. Start the app with run.bat or: powershell.exe -ExecutionPolicy Bypass -File .\run.ps1"
