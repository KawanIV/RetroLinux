@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0GerarISO.ps1" %*
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" echo A compilacao falhou. Confira as mensagens e os logs.
pause
exit /b %RC%
