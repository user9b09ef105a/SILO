@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\desk.ps1"
if errorlevel 1 (
  echo.
  echo SILO Desk failed to start.
  pause
)
endlocal
