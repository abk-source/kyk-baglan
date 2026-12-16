@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=py"
where py >nul 2>nul || set "PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe"
echo KYK Baglan - kesif: giris anini kaydetme
echo Sifrenizi yalniz bu pencereye siz yazarsiniz; hicbir yere kaydedilmez.
echo.
"%PY%" -m kesif.giris_kaydet
echo.
pause
