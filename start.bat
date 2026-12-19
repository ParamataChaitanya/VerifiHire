@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || python -m venv .venv || exit /b 1
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install -r requirements.txt -r requirements\requirements-audio.txt -r requirements\requirements-test.txt || exit /b 1
if not defined VERIFIHIRE_WHISPER if exist "..\..\work\whisper-base-en\model.bin" set "VERIFIHIRE_WHISPER=%CD%\..\..\work\whisper-base-en"
if not defined VERIFIHIRE_WHISPER (
  set "VERIFIHIRE_WHISPER=%CD%\.local\whisper-base-en"
  "%PY%" setup_voice.py || echo Audio setup unavailable. Other checks are enabled.
)
"%PY%" launch.py %*
