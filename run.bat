@echo off
rem Prepara o ambiente (.venv + dependencias) e abre o app. Logica em scripts\bootstrap.py.
cd /d "%~dp0"
where py >nul 2>nul && (py -3 scripts\bootstrap.py %*) || (python scripts\bootstrap.py %*)
if errorlevel 1 pause
