@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Please run start.bat first to install VerifiHire.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" security.py --first-admin
set "result=%errorlevel%"
pause
exit /b %result%

