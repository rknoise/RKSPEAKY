@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0"
title RKspeaky telepito
echo ==========================================
echo   RKspeaky - telepito (RTX 3090 / CUDA 12.8)
echo ==========================================
set PY=
py -3.11 --version >nul 2>&1 && set PY=py -3.11
if "%PY%"=="" (py -3.12 --version >nul 2>&1 && set PY=py -3.12)
if "%PY%"=="" (py -3.10 --version >nul 2>&1 && set PY=py -3.10)
if "%PY%"=="" (python --version >nul 2>&1 && set PY=python)
if "%PY%"=="" (
  echo HIBA: nincs Python. Telepitsd a Python 3.11-et: https://www.python.org/downloads/
  echo ^(telepitesnel pipald be: "Add python.exe to PATH"^)
  pause & exit /b 1
)
echo Python: %PY%
%PY% --version

echo.
echo [1/5] Fo kornyezet letrehozasa ^(UI + XTTS-v2 + Piper + Edge^)
if not exist env mkdir env
if not exist env\main\Scripts\python.exe %PY% -m venv env\main
if not exist env\main\Scripts\python.exe ( echo HIBA: a virtualis kornyezet nem johetett letre & pause & exit /b 1 )
env\main\Scripts\python.exe -m pip install --upgrade pip setuptools wheel

echo.
echo [2/5] PyTorch 2.8 + CUDA 12.8 ^(~3 GB letoltes^)
env\main\Scripts\python.exe -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
if errorlevel 1 ( echo HIBA a PyTorch telepitesekor & pause & exit /b 1 )

echo.
echo [3/5] Csomagok telepitese es ellenorzese
call fix_deps.bat auto
if errorlevel 1 ( echo HIBA: a csomagok telepitese nem sikerult - a fenti uzenet kell hozza & pause & exit /b 1 )
call fix_torch.bat auto
if errorlevel 1 ( pause & exit /b 1 )
env\main\Scripts\python.exe -c "import torch;print('CUDA elerheto:',torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')"

echo.
echo [4/5] Magyar referencia hangok ^(Piper^) + XTTS-v2 modell letoltese ^(~2 GB, egyszer^)
env\main\Scripts\python.exe tools\make_refs.py
set COQUI_TOS_AGREED=1
set TTS_HOME=%CD%\models\tts
env\main\Scripts\python.exe -c "from TTS.api import TTS; TTS('tts_models/multilingual/multi-dataset/xtts_v2'); print('XTTS-v2 modell kesz')"
if errorlevel 1 echo Figyelem: a modell letoltese nem sikerult most, az elso hangeloallitasnal ujra megprobalja.

echo.
echo [5/5] Opcionalis motorok ^(kulon kornyezetben, mindegyik ~5 GB^)
set /p F5=Telepitsem az F5-TTS magyar modellt? (i/n) [n]: 
if /i "!F5!"=="i" (
  if not exist env\f5\Scripts\python.exe %PY% -m venv env\f5
  env\f5\Scripts\python.exe -m pip install --upgrade pip
  env\f5\Scripts\python.exe -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
  env\f5\Scripts\python.exe -m pip install f5-tts soundfile huggingface_hub -c constraints-torch.txt
  env\f5\Scripts\python.exe -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
)
set /p VX=Telepitsem a VoxCPM2 magyar alfa modellt? (i/n) [n]: 
if /i "!VX!"=="i" (
  if not exist env\voxcpm\Scripts\python.exe %PY% -m venv env\voxcpm
  env\voxcpm\Scripts\python.exe -m pip install --upgrade pip
  env\voxcpm\Scripts\python.exe -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
  env\voxcpm\Scripts\python.exe -m pip install voxcpm soundfile librosa huggingface_hub -c constraints-torch.txt
  env\voxcpm\Scripts\python.exe -m pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
)
echo.
call make_shortcut.bat
echo.
echo ==========================================
echo  KESZ! Inditas: az asztali RKspeaky ikon vagy start.bat
echo ==========================================
pause
