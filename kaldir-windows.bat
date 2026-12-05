@echo off
rem Otomatik baslatmayi kaldirir; tus ayarlariniz silinmez.
set "TARGET=%LOCALAPPDATA%\TapNest\venv"
if not exist "%TARGET%\Scripts\python.exe" (
  echo TapNest kurulu degil.
  pause
  exit /b 0
)
"%TARGET%\Scripts\python.exe" -m tapnest --autostart off
echo Calisan kopya bilgisayari yeniden baslatinca kapanir.
echo Sonra su klasoru silebilirsiniz: %TARGET%
pause
