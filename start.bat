@echo off
cd /d "%~dp0"
set PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe
if not exist "%PY%" (
  echo Python 3.12 not found at %PY%
  echo Install Python 3.12 or edit start.bat with your python path.
  pause
  exit /b 1
)
echo Starting Art is Power at http://127.0.0.1:8080/
echo Leave this window open while browsing. Press Ctrl+C to stop.
"%PY%" scripts\serve.py -p 8080 --open
