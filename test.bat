@echo off
rem Harmonizer pro NVDA - automaticke testy (potrebuji numpy: py -3 -m pip install numpy)
setlocal
cd /d "%~dp0"
set PY=py -3
where py >nul 2>nul || set PY=python
%PY% tests\run_tests.py
if "%~1"=="" pause
endlocal
