@echo off
cd /d "%~dp0"
echo [RKspeaky] Hianyzo csomagok potlasa es ellenorzes... (par perc)
env\main\Scripts\python.exe -m pip install six setuptools wheel packaging "transformers>=4.57,<5"
env\main\Scripts\python.exe -m pip install -r requirements-main.txt -c constraints.txt
env\main\Scripts\python.exe -c "import webview,soundfile,pyloudnorm,num2words,edge_tts,piper; from TTS.api import TTS; import transformers;assert int(transformers.__version__.split('.')[0])<5,'transformers 5 nem kompatibilis';print('IMPORT OK',transformers.__version__)"
if errorlevel 1 (
  echo.
  echo HIBA: egy csomag meg mindig hianyzik - a fenti hibauzenet kell hozza.
  if /i not "%1"=="auto" pause
  exit /b 1
)
type nul > env\.deps3
echo [RKspeaky] Csomagok rendben.
if /i not "%1"=="auto" pause
exit /b 0
