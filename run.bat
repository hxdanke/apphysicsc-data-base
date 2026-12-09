@echo off
REM ---------------------------------------------------------------------------
REM  AP Physics C: Mechanics question bank - start the server
REM
REM  Prints the address to open on this computer and the one to type on a phone
REM  or tablet that is on the same Wi-Fi.  The page on this computer opens by
REM  itself once the server answers.  Arguments are passed to serve.py:
REM      run.bat                       every interface, port 8765, opens the page
REM      run.bat --no-open             serve only (no browser)
REM      run.bat --host 127.0.0.1      this computer only
REM      run.bat --port 8080 --reload  another port, restart on code edits
REM
REM  The interpreter is chosen by capability, not by name: the first Python 3
REM  that can import the server's dependencies wins, because a machine often has
REM  more than one Python and only one of them was set up for this app.
REM ---------------------------------------------------------------------------
setlocal
cd /d "%~dp0"
title AP Physics C Mechanics - Question Bank

set "PY="
set "PY_ANY="
if exist "%~dp0.venv\Scripts\python.exe" call :probe "%~dp0.venv\Scripts\python.exe"
if defined QB_PYTHON call :probe %QB_PYTHON%
call :probe py -3
call :probe python
if not defined PY call :probe "C:\Users\hxue7\.workbuddy\binaries\python\envs\default\Scripts\python.exe"

if defined PY goto start
if defined PY_ANY set "PY=%PY_ANY%"
if defined PY goto start

echo.
echo Python 3 was not found on this computer.
echo Install it from https://www.python.org/downloads/
echo and tick "Add python.exe to PATH" during setup, then run this file again.
echo.
pause
exit /b 1

:start
echo Starting the question bank ...
echo.
%PY% serve.py %*
set "CODE=%ERRORLEVEL%"

if not "%CODE%"=="0" (
  echo.
  echo The server stopped with exit code %CODE%.
  echo If this was "No module named uvicorn", install the dependencies:
  echo     %PY% -m pip install -r requirements.txt
  echo.
  pause
)
endlocal
exit /b %CODE%

REM ---------------------------------------------------------------------------
REM  :probe <python command> - remember the first one that works
REM  %* is the candidate command line, quotes included, so a path with spaces
REM  can be passed straight through to the actual start below.
REM ---------------------------------------------------------------------------
:probe
%* -V >nul 2>nul
if errorlevel 1 exit /b 0
if not defined PY_ANY set "PY_ANY=%*"
%* -c "import uvicorn, fastapi" >nul 2>nul
if errorlevel 1 exit /b 0
if not defined PY set "PY=%*"
exit /b 0
