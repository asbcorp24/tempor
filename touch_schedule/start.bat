@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 py -3 -m venv .venv || goto error
 .venv\Scripts\python.exe -m pip install -r requirements.txt || goto error
)
start "" http://localhost:5055
.venv\Scripts\python.exe app.py
pause
exit /b
:error
echo Installation failed
pause
