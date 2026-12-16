# KYK Baglan'i tek dosyalik .exe'ye cevirir. Cikti: dist\KYKBaglan.exe
#   powershell -ExecutionPolicy Bypass -File build.ps1
# (Windows PowerShell 5.1 BOM'suz UTF-8'i bozdugu icin bu dosyada Turkce harf yok.)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

py -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "Testler gecmedi; .exe uretilmedi." }

py -m araclar.simge_uret

py -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name KYKBaglan `
    --icon assets\simge.ico `
    --add-data "assets\simge.ico;assets" `
    --collect-data customtkinter `
    main.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller basarisiz oldu." }

Write-Host "Hazir: $PSScriptRoot\dist\KYKBaglan.exe"
