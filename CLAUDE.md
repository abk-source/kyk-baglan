# KYK Bağlan

KYK/GSB yurt Wi-Fi'sine (wifi.gsb.gov.tr) giriş sayfasını beklemeden giriş yapan Windows programı (Python + CustomTkinter).
Kullanıcı Türkçe konuşuyor ve Python'a yeni; açıklamalar ve arayüz metinleri Türkçe olsun.

- Tasarım: docs/2026-12-16-kyk-baglan-design.md
- Plan: docs/2026-12-16-kyk-baglan.md
- Portal ön bilgisi (GSB Pulse kodundan, doğrulanmadı): docs/portal-on-bilgi.md
- Durum: Task 1 (ayarlar), 2 (internet kontrolü), 5 (yeniden bağlanma), 6 (pencere + tray, `py main.py` /
  `4_programi_ac.bat`), 7 (`acilis.py`, `build.ps1` → `dist\KYKBaglan.exe`, README) bitti; 45 test geçiyor.
  Task 7 Step 5 (exe ile yurtta elle kontrol) Task 3-4'ten sonra.
  `portal.py`'deki `giris_yap`/`kota_oku`/`diger_oturumu_kapat` şimdilik YER TUTUCU (HenuzYazilmadi fırlatır).
  Task 0 araçları hazır, henüz çalıştırılmadı: `py -m kesif.sayfa_indir` (şifresiz, Claude çalıştırabilir),
  `3_kesif_giris.bat` / `py -m kesif.giris_kaydet` (yalnız kullanıcı kendi terminalinde çalıştırır).
  Sıradaki: Task 0 (keşif, yurt ağında), sonra Task 3-4 (portal girişi, kota), 6 (arayüz), 7 (.exe).
- Git: `C:\Program Files\Git\cmd\git.exe`, dal `main`.
- Testler: `py -m pytest -q`

Kurallar:
- Kullanıcının şifresini asla sorma, yazma, log'a koyma. Keşifte giriş isteğini kullanıcı kendisi yapar; kaydedilen sayfalardan kişisel bilgiler silinir.
- SSL/sertifika doğrulaması asla kapatılmaz (`verify=False` yok); doğrulanamazsa şifre gönderilmez (README'de söz verildi).
- Portala art arda/paralel istek atan "zorlama" ve filtre aşma (VPN/WARP) özellikleri eklenmez.
- BIOS, sürücü ya da benzeri sistem güncellemelerini kullanıcıya sormadan kurma.
