@echo off
rem Harmonizer pro NVDA - vydani nove verze na GitHubu
rem Pouziti: release.bat 1.4.0
rem Predtim dopiste do changelog.md oddil "## 1.4.0" a vse commitnete.
setlocal
cd /d "%~dp0"
if "%~1"=="" (
  echo Zadejte verzi, napriklad: release.bat 1.4.0
  pause
  exit /b 1
)
set PY=py -3
where py >nul 2>nul || set PY=python
%PY% buildTools\release.py %*
if errorlevel 1 (
  echo Vydani se nepodarilo.
  pause
  exit /b 1
)
endlocal
