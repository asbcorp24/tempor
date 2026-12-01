@echo off
setlocal
set "TARGET=%~dp0start.bat"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$shell=New-Object -ComObject WScript.Shell; $startup=[Environment]::GetFolderPath('Startup'); $shortcut=$shell.CreateShortcut((Join-Path $startup 'Touch Schedule.lnk')); $shortcut.TargetPath=$env:ComSpec; $shortcut.Arguments='/c ""%TARGET%""'; $shortcut.WorkingDirectory='%~dp0'; $shortcut.WindowStyle=7; $shortcut.Save(); Write-Host 'Touch Schedule added to Windows startup.'"
if errorlevel 1 (
 echo Could not add to startup.
) else (
 echo Ready. The timetable will open automatically after Windows login.
)
pause
