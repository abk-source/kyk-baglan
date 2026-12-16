@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=py"
where py >nul 2>nul || set "PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe"
echo KYK Baglan - kesif
echo.
echo [1/2] Giris sayfasi indiriliyor (sifre GEREKMEZ)...
"%PY%" -m kesif.sayfa_indir
if errorlevel 1 (
    echo.
    echo Giris sayfasi indirilemedi. GSBWIFI'ye bagli misiniz, SplitWire kapali mi?
    pause
    exit /b 1
)
echo.
echo [2/2] Giris anini kaydetme.
echo Sifrenizi yalniz bu pencereye siz yazarsiniz; hicbir yere kaydedilmez.
echo.
"%PY%" -m kesif.giris_kaydet
echo.
pause
