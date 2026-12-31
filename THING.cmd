@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
 python setup_thing.py --install %*
) else (
 py -3 setup_thing.py --install %*
)
if errorlevel 1 pause
