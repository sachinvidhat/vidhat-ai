@echo off
rem Sets up Vidhat AI in this folder. Nothing is installed anywhere else and no administrator rights are needed.
title Vidhat AI setup
cd /d "%~dp0files"
if not exist "engines" mkdir "engines"
if exist "engines\uv.exe" goto python
echo Getting the Python installer...
curl.exe -L --fail --progress-bar -o "engines\uv.zip" https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip || goto failed
tar -xf "engines\uv.zip" -C "engines" || goto failed
del "engines\uv.zip"
:python
set UV_PYTHON_INSTALL_DIR=%~dp0files\engines\python
if not exist "python\Scripts\python.exe" "engines\uv.exe" venv --python 3.12 python || goto failed
echo Adding the packages for documents, pictures, data and speech...
"engines\uv.exe" pip install --python "python\Scripts\python.exe" -r "..\requirements.txt" || goto failed
"python\Scripts\python.exe" program\setup.py %* || goto failed
pause
exit /b 0
:failed
echo.
echo The setup stopped. The reason is above. Run install.bat again to continue.
pause
exit /b 1
