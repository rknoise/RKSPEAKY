@echo off
cd /d "%~dp0"
if not exist env\main\Scripts\pythonw.exe ( echo Eloszor futtasd az install.bat-ot! & pause & exit /b 1 )
if not exist env\.torch28 call fix_torch.bat auto
if not exist env\.deps3 call fix_deps.bat auto
start "" env\main\Scripts\pythonw.exe app\main.py
