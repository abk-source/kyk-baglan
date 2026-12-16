# KYK Bağlan

KYK/GSB yurt Wi-Fi'sine (wifi.gsb.gov.tr) giriş sayfasını beklemeden giriş yapan Windows programı (Python + CustomTkinter).
Kullanıcı Türkçe konuşuyor ve Python'a yeni; açıklamalar ve arayüz metinleri Türkçe olsun.

- Tasarım: docs/2026-12-16-kyk-baglan-design.md
- Plan: docs/2026-12-16-kyk-baglan.md
- Durum: Task 1 (ayarlar), Task 2 (internet kontrolü), Task 5 (yeniden bağlanma döngüsü) bitti, 37 test geçiyor.
  Task 0 araçları hazır, henüz çalıştırılmadı: `py -m kesif.sayfa_indir` (şifresiz, Claude çalıştırabilir),
  `3_kesif_giris.bat` / `py -m kesif.giris_kaydet` (yalnız kullanıcı kendi terminalinde çalıştırır).
  Sıradaki: Task 0 (keşif, yurt ağında), sonra Task 3-4 (portal girişi, kota), 6 (arayüz), 7 (.exe).
- Git: `C:\Program Files\Git\cmd\git.exe`, dal `main`.
- Testler: `py -m pytest -q`

Kurallar:
- Kullanıcının şifresini asla sorma, yazma, log'a koyma. Keşifte giriş isteğini kullanıcı kendisi yapar; kaydedilen sayfalardan kişisel bilgiler silinir.
- Portala art arda/paralel istek atan "zorlama" ve filtre aşma (VPN/WARP) özellikleri eklenmez.
- BIOS, sürücü ya da benzeri sistem güncellemelerini kullanıcıya sormadan kurma.
