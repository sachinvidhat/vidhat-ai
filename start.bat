@echo off
rem Starts Vidhat AI and opens the chat page.
title Vidhat AI
cd /d "%~dp0"
if not exist "app\models.ini" (echo Please run install.bat first. & pause & exit /b 1)
curl.exe -s -f -o nul -m 3 http://127.0.0.1:8090/health && goto page
start "Vidhat AI - keep open, close to stop" /min /d "%~dp0app" "%~dp0python\Scripts\python.exe" server.py
for /l %%I in (1,1,60) do (
  curl.exe -s -f -o nul -m 3 http://127.0.0.1:8090/health && goto page
  timeout /t 1 /nobreak >nul
)
echo Vidhat AI did not start. Run "python\Scripts\python.exe app\server.py" here to see why.
pause
exit /b 1
:page
start "" http://127.0.0.1:8090/
