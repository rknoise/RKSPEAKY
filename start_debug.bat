@echo off
cd /d "%~dp0"
if not exist env\.torch28 call fix_torch.bat auto
if not exist env\.deps3 call fix_deps.bat auto
env\main\Scripts\python.exe app\main.py
pause
