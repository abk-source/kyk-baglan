# KYK BaÄŸlan

KYK/GSB yurt Wi-Fi'sine (wifi.gsb.gov.tr) giriÅŸ sayfasÄ±nÄ± beklemeden giriÅŸ yapan Windows programÄ± (Python + CustomTkinter).
KullanÄ±cÄ± TÃ¼rkÃ§e konuÅŸuyor ve Python'a yeni; aÃ§Ä±klamalar ve arayÃ¼z metinleri TÃ¼rkÃ§e olsun.

- TasarÄ±m: docs/2026-12-16-kyk-baglan-design.md
- Plan: docs/2026-12-16-kyk-baglan.md
- Portal Ã¶n bilgisi (GSB Pulse kodundan, doÄŸrulanmadÄ±): docs/portal-on-bilgi.md
- Durum: Task 0-7 kodu bitti (+ bağlıyken 5 dk'da bir kota); 84 test geÃ§iyor. Kalan: yurtta .exe ile elle kontrol (Task 6 Step 5 / Task 7 Step 5).
  Task 0 fixture'larÄ±: tests/fixtures (giriÅŸ sayfasÄ± + baÅŸarÄ±lÄ± giriÅŸ). "HatalÄ± ÅŸifre" ve "baÅŸka cihaz"
  sayfalarÄ± HENÃœZ kaydedilmedi: `diger_oturumu_kapat` GSB Pulse notlarÄ±na gÃ¶re yazÄ±ldÄ±, doÄŸrulanmadÄ±.
  KeÅŸif aracÄ±: `3_kesif_giris.bat` (yalnÄ±z kullanÄ±cÄ± Ã§alÄ±ÅŸtÄ±rÄ±r; menÃ¼ 2 = hatalÄ± ÅŸifre, 3 = baÅŸka cihaz).
- KullanÄ±cÄ±nÄ±n bilgisayarÄ±nda SplitWire-Turkey var; `dnscrypt-proxy` servisi DNS'i 127.0.0.1'e Ã§ekiyor ve
  wifi.gsb.gov.tr Ã§Ã¶zÃ¼lemiyor (bilgisayarda giriÅŸ sayfasÄ±nÄ±n aÃ§Ä±lmamasÄ±nÄ±n sebebi). GSBWIFI'de servis
  durdurulmalÄ±, Wi-Fi DNS'i otomatik olmalÄ±. 2026-12-16'da kullanÄ±cÄ± servisi durdurdu.
- Git: `C:\Program Files\Git\cmd\git.exe`, dal `main`.
- Testler: `py -m pytest -q`

Kurallar:
- KullanÄ±cÄ±nÄ±n ÅŸifresini asla sorma, yazma, log'a koyma. KeÅŸifte giriÅŸ isteÄŸini kullanÄ±cÄ± kendisi yapar; kaydedilen sayfalardan kiÅŸisel bilgiler silinir.
- SSL/sertifika doÄŸrulamasÄ± asla kapatÄ±lmaz (`verify=False` yok); doÄŸrulanamazsa ÅŸifre gÃ¶nderilmez (README'de sÃ¶z verildi).
- Portala art arda/paralel istek atan "zorlama" ve filtre aÅŸma (VPN/WARP) Ã¶zellikleri eklenmez.
- BIOS, sÃ¼rÃ¼cÃ¼ ya da benzeri sistem gÃ¼ncellemelerini kullanÄ±cÄ±ya sormadan kurma.
