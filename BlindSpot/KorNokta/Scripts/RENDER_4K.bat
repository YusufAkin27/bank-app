@echo off
setlocal
title KOR NOKTA - 4K Render
chcp 65001 >nul
set "BS_ROOT=%~dp0..\.."
set "BS_ARGS=%*"
if not exist "%~dp0..\..\Tools\bs_lib.ps1" (
  echo Tools klasoru eksik. ZIP dosyasini once tamamen cikarin, sonra bu dosyayi calistirin.
  pause
  exit /b 1
)
powershell -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$u=[Text.Encoding]::UTF8; $r=$env:BS_ROOT; . ([ScriptBlock]::Create([IO.File]::ReadAllText((Join-Path $r 'Tools\bs_lib.ps1'),$u))); & ([ScriptBlock]::Create([IO.File]::ReadAllText((Join-Path $r 'KorNokta\Scripts\render_4k.ps1'),$u)))"
set "BS_CODE=%ERRORLEVEL%"
echo.
pause
exit /b %BS_CODE%
