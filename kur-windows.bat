@echo off
rem TapNest'i bu bilgisayara kurar ve oturum acilinca baslatir.
setlocal
cd /d "%~dp0"
set "TARGET=%LOCALAPPDATA%\TapNest\venv"
set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1 || set "PY=python"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if errorlevel 1 (
  echo Python 3.11 veya uzeri gerekli: https://www.python.org/downloads/
  echo Kurarken "Add python.exe to PATH" kutusunu isaretleyin.
  pause
  exit /b 1
)
echo Kuruluyor, internet gerekir...
%PY% -m venv "%TARGET%" || goto :error
"%TARGET%\Scripts\python.exe" -m pip install --quiet --upgrade --force-reinstall . || goto :error
"%TARGET%\Scripts\python.exe" -m tapnest --autostart on || goto :error
timeout /t 3 >nul
start "" http://localhost:8765/editor
echo.
echo Hazir. Ayar sayfasi: http://localhost:8765/editor
echo Windows Guvenlik Duvari sorarsa yalniz "Ozel aglar" icin izin verin.
pause
exit /b 0
:error
echo Kurulum basarisiz. Yukaridaki hata mesajini kaydedin.
pause
exit /b 1
