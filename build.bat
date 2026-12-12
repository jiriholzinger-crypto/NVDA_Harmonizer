@echo off
rem Harmonizer pro NVDA - sestaveni doplnku (vysledek je ve slozce dist)
rem Pouziti: build.bat            verze z manifest.ini
rem          build.bat --version 1.4.0
setlocal
cd /d "%~dp0"
set PY=py -3
where py >nul 2>nul || set PY=python
%PY% buildTools\build.py %*
if errorlevel 1 (
  echo.
  echo Sestaveni selhalo.
  if "%~1"=="" pause
  exit /b 1
)
echo.
echo Hotovo. Balicek .nvda-addon je ve slozce dist.
if "%~1"=="" pause
endlocal
