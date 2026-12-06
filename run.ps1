# SEB Exam Journey E2E kit - Windows entry point.  Usage: .\run.ps1 help
# Copyright (c) 2026 nexterday (https://github.com/nexterday) - MIT License.
# Easiest way on Windows: run the kit inside WSL2 (see docs/01-quickstart.md) and use ./run.sh there.
# This script just forwards to run.sh through WSL (or Git Bash) so you do not have to think about it.
param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Args)
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (Get-Command wsl -ErrorAction SilentlyContinue) {
  $p = (wsl wslpath -a "$here").Trim()
  wsl bash -lc "cd '$p' && ./run.sh $($Args -join ' ')"
} elseif (Get-Command bash -ErrorAction SilentlyContinue) {
  Push-Location $here; bash ./run.sh @Args; Pop-Location
} else {
  Write-Host "Please install WSL2 (run 'wsl --install' in an Administrator PowerShell, reboot) and try again." -ForegroundColor Red
  exit 1
}
