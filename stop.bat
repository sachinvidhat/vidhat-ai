@echo off
rem Stops Vidhat AI and frees its memory.
powershell -NoProfile -Command "$f='%~dp0app'; Get-CimInstance Win32_Process | Where-Object { ($_.ExecutablePath -like \"$f\*\" -and $_.Name -eq 'llama-server.exe') -or ($_.Name -like 'python*.exe' -and $_.CommandLine -like '*server.py*' -and $_.ExecutablePath -like '%~dp0*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
echo Stopped.
