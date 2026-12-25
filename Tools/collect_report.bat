@echo off
setlocal
title BLIND SPOT - Report
chcp 65001 >nul
set "BS_ROOT=%~dp0.."
set "BS_SCRIPT=collect_report.ps1"
if not exist "%~dp0bs_lib.ps1" (
  echo Tools klasoru eksik. ZIP dosyasini once tamamen cikarin, sonra bu dosyayi calistirin.
  pause
  exit /b 1
)
powershell -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$u=[Text.Encoding]::UTF8; $d=Join-Path $env:BS_ROOT 'Tools'; . ([ScriptBlock]::Create([IO.File]::ReadAllText((Join-Path $d 'bs_lib.ps1'),$u))); & ([ScriptBlock]::Create([IO.File]::ReadAllText((Join-Path $d $env:BS_SCRIPT),$u)))"
set "BS_CODE=%ERRORLEVEL%"
echo.
pause
exit /b %BS_CODE%
