$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "Aerospace Screw Strength Calculator Launcher" -ForegroundColor Cyan
Write-Host "------------------------------------------"

$ScriptFolder = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptFolder

if (-not (Test-Path ".\app.py")) {
    Write-Host "ERROR: app.py was not found in this folder." -ForegroundColor Red
    Read-Host "Press Enter to close"
    exit 1
}

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: Python was not found." -ForegroundColor Red
    Read-Host "Press Enter to close"
    exit 1
}

if (Test-Path ".\requirements.txt") {
    python -m pip install -r requirements.txt
}

python app.py

Read-Host "Press Enter to close"
