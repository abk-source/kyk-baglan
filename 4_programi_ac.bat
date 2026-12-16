@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=py"
where py >nul 2>nul || set "PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe"
echo KYK Baglan aciliyor... (Bu pencereyi kapatirsaniz program da kapanir.)
"%PY%" main.py
