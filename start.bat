@echo off
rem Starts Vidhat AI in the background and opens the chat page. stop.bat turns it off.
title Vidhat AI
cd /d "%~dp0"
if not exist "files\models.ini" (echo Please run install.bat first. & pause & exit /b 1)
curl.exe -s -f -o nul -m 3 http://127.0.0.1:8090/health && goto page
start "" /d "%~dp0files\program" "%~dp0files\python\Scripts\pythonw.exe" start.py
for /l %%I in (1,1,60) do (
  curl.exe -s -f -o nul -m 3 http://127.0.0.1:8090/health && goto page
  timeout /t 1 /nobreak >nul
)
echo Vidhat AI did not start. The reason is in files\logs\server.log.
pause
exit /b 1
:page
start "" http://127.0.0.1:8090/
