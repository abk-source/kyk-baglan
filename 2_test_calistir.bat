@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=py"
where py >nul 2>nul || set "PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe"
echo Kutuphaneler kuruluyor...
"%PY%" -m pip install -q -r requirements.txt
echo.
echo Testler calisiyor...
"%PY%" -m pytest -q
echo.
echo Son satirda "24 passed" yaziyorsa her sey tamam.
pause
