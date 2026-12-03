@echo off
cd /d "%~dp0"

:: Detect Python
where py >nul 2>nul
if not errorlevel 1 (
  set PYTHON=py -3
  goto :have_python
)
where python >nul 2>nul
if not errorlevel 1 (
  set PYTHON=python
  goto :have_python
)

echo.
echo Python was not found on this machine.
echo Download and install it from https://www.python.org/downloads/
echo Make sure to tick "Add Python to PATH" during installation.
echo.
echo On macOS or Linux, open a terminal in this folder and run:
echo   bash start.sh
echo.
pause
exit /b 1

:have_python

:: Pull latest code if git is available and this is a working tree
where git >nul 2>nul
if not errorlevel 1 (
  git rev-parse --is-inside-work-tree >nul 2>nul
  if not errorlevel 1 (
    echo Checking for updates...
    git pull --ff-only --quiet 2>nul
    if errorlevel 1 (
      echo Could not update automatically. Visit https://github.com/Pyurah/right-order
    )
  )
)

echo Checking requirements...
%PYTHON% -m pip install -r requirements.txt -q --disable-pip-version-check
if errorlevel 1 (
  echo.
  echo WARNING: Some requirements could not be installed.
  echo The app will still start but PDF sources may not load.
  echo.
)

%PYTHON% server.py
pause
