@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo KYKBaglan.exe olusturuluyor (birkac dakika surebilir)...
powershell -NoProfile -ExecutionPolicy Bypass -File build.ps1
echo.
echo Cikti: dist\KYKBaglan.exe
pause
