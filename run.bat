@echo off
title All-in-One Assistant Pro
cd /d "%~dp0"

set PYTHON=
where py >nul 2>&1 && set PYTHON=py -3
if not defined PYTHON (
  where python >nul 2>&1 && set PYTHON=python
)
if not defined PYTHON (
  echo Python was not found. Install Python 3.9 or newer from python.org
  echo and tick "Add python.exe to PATH" on the first screen.
  echo.
  pause
  exit /b 1
)

%PYTHON% main.py
if errorlevel 1 pause
exit /b 0
