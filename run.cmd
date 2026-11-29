@echo off
setlocal
cd /d "%~dp0"
powershell -NoProfile -File "%~dp0run.ps1" %*
exit /b %errorlevel%

