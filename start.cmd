@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0distriflow\start.ps1" %*
if errorlevel 1 (
  echo.
  echo Startup failed. See the message above.
  exit /b 1
)
