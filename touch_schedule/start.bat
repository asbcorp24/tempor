@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 py -3 -m venv .venv || goto error
 .venv\Scripts\python.exe -m pip install -r requirements.txt || goto error
)
if "%TOUCH_SCHEDULE_ADMIN_PASSWORD%"=="" echo WARNING: set TOUCH_SCHEDULE_ADMIN_PASSWORD to enable administrator login
start "" http://localhost:5055
.venv\Scripts\python.exe app.py
pause
exit /b
:error
echo Installation failed
pause
