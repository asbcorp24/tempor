@echo off
setlocal
cd /d "%~dp0"
set "URL=http://localhost:5055/"

if not exist .venv\Scripts\python.exe (
    py -3 -m venv .venv || goto error
    .venv\Scripts\python.exe -m pip install -r requirements.txt || goto error
)

echo Starting Touch Schedule server...
start "Touch Schedule Server" /min cmd /c ""%CD%\.venv\Scripts\python.exe" "%CD%\app.py""

echo Waiting for the server...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$u='%URL%health'; for($i=0;$i -lt 40;$i++){try{$r=Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 $u;if($r.StatusCode -eq 200){exit 0}}catch{};Start-Sleep -Seconds 1};exit 1"
if errorlevel 1 (
    echo Server did not start. Check the server window.
    pause
    exit /b 1
)

echo Opening the timetable in full-screen kiosk mode...
set "EDGE=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" set "EDGE=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if exist "%EDGE%" (
    start "" "%EDGE%" --kiosk "%URL%" --edge-kiosk-type=fullscreen --no-first-run
    exit /b 0
)

set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if exist "%CHROME%" (
    start "" "%CHROME%" --kiosk "%URL%" --no-first-run
    exit /b 0
)

start "" "%URL%"
exit /b 0

:error
echo Installation failed
pause
exit /b 1
