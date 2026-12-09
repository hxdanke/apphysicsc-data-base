@echo off
REM ---------------------------------------------------------------------------
REM  AP Physics C: Mechanics question bank - start the server
REM
REM  Prints the address to open on this computer and the one to type on a phone
REM  or tablet that is on the same Wi-Fi.  Arguments are passed to serve.py:
REM      run.bat                       every interface, port 8765
REM      run.bat --host 127.0.0.1      this computer only
REM      run.bat --port 8080 --reload  another port, restart on code edits
REM ---------------------------------------------------------------------------
setlocal
cd /d "%~dp0"
title AP Physics C Mechanics - Question Bank

set "PY="
py -3 -V >nul 2>nul && set "PY=py -3"
if not defined PY (
  python -V >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo.
  echo Python 3 was not found on this computer.
  echo Install it from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during setup, then run this file again.
  echo.
  pause
  exit /b 1
)

%PY% serve.py %*
set "CODE=%ERRORLEVEL%"

if not "%CODE%"=="0" (
  echo.
  echo The server stopped with exit code %CODE%.
  echo If this is a "module not found" error, run: %PY% -m pip install -r requirements.txt
  echo.
  pause
)
endlocal
exit /b %CODE%
