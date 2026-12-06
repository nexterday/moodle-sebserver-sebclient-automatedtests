# Real SEB check on Windows. Right-click -> "Run with PowerShell", or:  .\run-real-client.ps1
# Copyright (c) 2026 nexterday (https://github.com/nexterday) - MIT License.
$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $root
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
  Write-Host "Python is missing. Install it from https://www.python.org/downloads/ (tick 'Add python.exe to PATH')." -ForegroundColor Red; exit 1 }
if (-not (Test-Path ".venv-real")) { python -m venv .venv-real }
& ".\.venv-real\Scripts\python.exe" -m pip install --quiet requests pyyaml
& ".\.venv-real\Scripts\python.exe" real-client\real_client_check.py @args
