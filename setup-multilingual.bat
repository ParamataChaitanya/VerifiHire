@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run start.bat first.
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install --only-binary=:all: tesserocr==2.13.0 || exit /b 1
".venv\Scripts\python.exe" setup_multilingual.py
