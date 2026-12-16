@echo off
chcp 65001 >nul
echo Python 3.12 kuruluyor (resmi kaynak: winget)...
winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
echo.
echo Bitti. Simdi 2_test_calistir.bat dosyasina cift tikla.
pause
