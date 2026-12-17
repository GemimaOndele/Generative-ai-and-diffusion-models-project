@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python 3.12 est requis. Installez Python avant de lancer RoboCare.
  pause
  exit /b 1
)
echo RoboCare Sentinel - MVP local. Les comptes sont des comptes de demonstration.
echo Une fois le serveur demarre, ouvrir http://127.0.0.1:8765 dans Chrome ou Edge.
echo Mode hors ligne par defaut. Pour AI4I : Lancer_RoboCare.cmd --download-ai4i
python scripts\run_rcs_mvp.py %*
pause
