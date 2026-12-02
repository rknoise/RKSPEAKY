@echo off
cd /d "%~dp0"
set "ROOT=%CD%"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\RKspeaky.lnk'); $s.TargetPath='%ROOT%\env\main\Scripts\pythonw.exe'; $s.Arguments='\"%ROOT%\app\main.py\"'; $s.WorkingDirectory='%ROOT%'; $s.IconLocation='%ROOT%\assets\icon.ico'; $s.Description='RKspeaky - lokalis magyar TTS'; $s.Save()"
echo Asztali parancsikon letrehozva: RKspeaky
