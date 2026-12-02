@echo off
cd /d "%~dp0"
set CHK=import torch,sys;sys.exit(0 if torch.__version__.startswith('2.8') else 1)
env\main\Scripts\python.exe -c "%CHK%" >nul 2>&1
if not errorlevel 1 goto done
echo [RKspeaky] PyTorch 2.8-ra valtas (torchcodec nelkul mukodik)... ez par percig tarthat
env\main\Scripts\python.exe -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
if exist env\f5\Scripts\python.exe env\f5\Scripts\python.exe -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
if exist env\voxcpm\Scripts\python.exe env\voxcpm\Scripts\python.exe -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
env\main\Scripts\python.exe -c "%CHK%" >nul 2>&1
if errorlevel 1 (
  echo HIBA: a PyTorch 2.8 telepitese nem sikerult.
  if /i not "%1"=="auto" pause
  exit /b 1
)
:done
type nul > env\.torch28
echo [RKspeaky] PyTorch rendben.
if /i not "%1"=="auto" pause
exit /b 0
