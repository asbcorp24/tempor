@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller || goto error
.venv\Scripts\python.exe -m PyInstaller --noconfirm --onefile --name TouchSchedule --add-data "templates;templates" app.py || goto error
echo Built dist\TouchSchedule.exe
pause
exit /b
:error
echo Build failed
pause
