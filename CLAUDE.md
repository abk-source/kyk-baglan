# KYK Bağlan

KYK/GSB yurt Wi-Fi'sine (wifi.gsb.gov.tr) giriş sayfasını beklemeden giriş yapan Windows programı (Python + CustomTkinter).
Kullanıcı Türkçe konuşuyor ve Python'a yeni; açıklamalar ve arayüz metinleri Türkçe olsun.

- Tasarım: docs/2026-12-16-kyk-baglan-design.md
- Plan: docs/2026-12-16-kyk-baglan.md
- Portal ön bilgisi (GSB Pulse kodundan, doğrulanmadı): docs/portal-on-bilgi.md
- Durum: Task 0-7 kodu bitti (+ bağlıyken 5 dk'da bir kota, DNS yedeği, TC maskesi, radar + deneysel yayıncı geçişi); 110 test geçiyor. Kalan: yurtta .exe ile elle kontrol (Task 6 Step 5 / Task 7 Step 5).
  Task 0 fixture'ları: tests/fixtures (giriş sayfası + başarılı giriş). "Hatalı şifre" ve "başka cihaz"
  sayfaları HENÜZ kaydedilmedi: `diger_oturumu_kapat` GSB Pulse notlarına göre yazıldı, doğrulanmadı.
  Keşif aracı: `3_kesif_giris.bat` (yalnız kullanıcı çalıştırır; menü 2 = hatalı şifre, 3 = başka cihaz).
- Kullanıcının bilgisayarında SplitWire-Turkey var; `dnscrypt-proxy` servisi DNS'i 127.0.0.1'e çekiyor ve
  wifi.gsb.gov.tr çözülemiyor (bilgisayarda giriş sayfasının açılmamasının sebebi). GSBWIFI'de servis
  durdurulmalı, Wi-Fi DNS'i otomatik olmalı. 2026-12-16'da kullanıcı servisi durdurdu, sonra yeniden başladı.
  Çözüm programda: `kyk_baglan/dns_yedek.py` sistem DNS'i bulamazsa YALNIZ wifi.gsb.gov.tr'yi DHCP DNS'ine
  sorar (Windows DnsQuery_W; yurtta Python'un elle UDP sorgusuna cevap gelmedi). Sertifika yine doğrulanır.
- Git: `C:\Program Files\Git\cmd\git.exe`, dal `main`.
- Testler: `py -m pytest -q`
- Dosyaları Windows PowerShell 5.1'in Get-Content/Set-Content'iyle düzenleme: BOM'suz UTF-8'i bozar.

Kurallar:
- Kullanıcının şifresini asla sorma, yazma, log'a koyma. Keşifte giriş isteğini kullanıcı kendisi yapar; kaydedilen sayfalardan kişisel bilgiler silinir.
- SSL/sertifika doğrulaması asla kapatılmaz (`verify=False` yok); doğrulanamazsa şifre gönderilmez (README'de söz verildi).
- Portala art arda/paralel istek atan "zorlama" ve filtre aşma (VPN/WARP) özellikleri eklenmez.
- BIOS, sürücü ya da benzeri sistem güncellemelerini kullanıcıya sormadan kurma.
