@echo off
setlocal
title VerifiHire
cd /d "%~dp0" || exit /b 1
set "STREAMLIT_SERVER_HEADLESS=false"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" goto setup
if /i "%~1"=="--verify" goto launch
curl.exe --noproxy "*" -fsS --max-time 2 http://127.0.0.1:8504/_stcore/health 2>nul | findstr /i /x "ok" >nul
if not errorlevel 1 (
    start "" "http://127.0.0.1:8504/"
    exit /b 0
)
:launch
if exist "..\..\work\whisper-base-en\model.bin" set "VERIFIHIRE_WHISPER=%CD%\..\..\work\whisper-base-en"
echo Starting VerifiHire. Keep this window open while using the app.
echo Dashboard: http://127.0.0.1:8504/
"%PY%" launch.py %*
goto finish
:setup
echo Preparing VerifiHire for the first time...
call start.bat %*
:finish
if not errorlevel 1 exit /b 0
echo VerifiHire could not start. Check the error above or run start.bat to repair dependencies.
pause
exit /b 1
