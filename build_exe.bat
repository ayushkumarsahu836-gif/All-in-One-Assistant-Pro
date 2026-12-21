@echo off
setlocal
title Build All-in-One Assistant Pro
cd /d "%~dp0"

echo All-in-One Assistant Pro - Windows build
echo.

set PYTHON=
where py >nul 2>&1 && set PYTHON=py -3
if not defined PYTHON (
  where python >nul 2>&1 && set PYTHON=python
)
if not defined PYTHON goto nopython

echo Step 1 of 3: checking Python.
%PYTHON% --version
if errorlevel 1 goto nopython

echo.
echo Step 2 of 3: installing PyInstaller if it is missing.
%PYTHON% -m pip install --upgrade pyinstaller
if errorlevel 1 goto failed

echo.
echo Step 3 of 3: building the exe. This takes a minute or two.
%PYTHON% -m PyInstaller --noconfirm --clean --onefile --name All-in-One-Assistant-Pro --console main.py
if errorlevel 1 goto failed

echo.
echo Build finished.
echo The exe is in the dist folder, as All-in-One-Assistant-Pro.exe
echo Start it from a Command Prompt so you can read and hear its output.
echo.
pause
exit /b 0

:nopython
echo.
echo Python was not found on this computer.
echo Install Python 3.9 or newer from python.org, tick "Add python.exe to PATH"
echo on the first screen of the installer, then run this file again.
echo.
pause
exit /b 1

:failed
echo.
echo The build failed. The messages above say why.
echo Copy them into an issue if you need help.
echo.
pause
exit /b 1
