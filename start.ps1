# Windows: launch without activating the venv or changing machine execution policy.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create the virtual environment." }
}
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }
& $python setup_local.py
if ($LASTEXITCODE -ne 0) { throw "Environment setup failed." }
& $python -m backend.database
if ($LASTEXITCODE -ne 0) { throw "Database connection or initialization failed." }
Write-Host "Open http://127.0.0.1:5000 in your browser."
& $python -m backend.app
