@echo off
REM Build RPSLSPro.exe with PyInstaller (uses project venv python 3.12)
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] No existe .venv - crea uno con:  py -3.12 -m venv .venv
  exit /b 1
)
call .venv\Scripts\activate.bat
REM Sin --collect-all: el hook de PyInstaller incluye solo los modulos Qt
REM usados (~59MB). Con --collect-all serian ~262MB innecesarios.
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name RPSLSPro ^
  main.py
echo.
echo Resultado: dist\RPSLSPro.exe
endlocal
