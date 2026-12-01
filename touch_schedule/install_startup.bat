@echo off
setlocal
cd /d "%~dp0"
if exist "dist\TouchSchedule.exe" (
    set "TARGET=%~dp0dist\TouchSchedule.exe"
    set "WORKDIR=%~dp0dist"
) else (
    set "TARGET=%~dp0start.bat"
    set "WORKDIR=%~dp0"
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$shell=New-Object -ComObject WScript.Shell; $startup=[Environment]::GetFolderPath('Startup'); $shortcut=$shell.CreateShortcut((Join-Path $startup 'Touch Schedule.lnk')); $shortcut.TargetPath='%TARGET%'; $shortcut.WorkingDirectory='%WORKDIR%'; $shortcut.WindowStyle=7; $shortcut.Save(); Write-Host 'Touch Schedule added to Windows startup.'"
if errorlevel 1 (
 echo Could not add to startup.
) else (
 echo Ready. Windows will start the selected EXE or start.bat after login.
)
pause
