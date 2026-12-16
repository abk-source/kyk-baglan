# KYK Bağlan — Tasarım (taslak, onay bekliyor)

Çalışma adı: **KYK Bağlan** (isim kullanıcıya ait, değişebilir).

## Amaç ve neden
Kullanıcı KYK yurdunda (GSBWIFI) kalıyor. Bilgisayarında (Windows) GSB giriş sayfası
(wifi.gsb.gov.tr) çoğu zaman hiç açılmıyor; telefonda açılıyor. Yani portal çalışıyor,
bilgisayar yönlendirmeyi kaçırıyor. Kullanıcı bunu çözen, kendi yazdığı bir program
istiyor; aynı zamanda CV'sine koyabileceği gerçek bir proje.

## Hedefler (v1)
- Giriş sayfasını beklemeden, kullanıcı adı/şifreyi doğrudan portala gönderip oturum açmak.
- Tek pencere: büyük **Bağlan** butonu + durum (Bağlı / Bağlanıyor / Portal cevap vermiyor / Hatalı şifre / Başka cihaz bağlı).
- Hesap bir kez girilir; şifre Windows Kimlik Bilgisi Yöneticisi'nde (keyring) saklanır, düz metin dosyada asla.
- Otomatik yeniden bağlanma: ~30 sn'de bir internet kontrolü; kopunca sakin aralıklarla tekrar giriş (ör. 15 sn → 30 sn → 60 sn, üst sınır 2 dk).
- Kota kartı: kalan genel kota, sosyal medya kotası, kalan gün (portal sayfasından okunur).
- Başka cihaz oturumu varsa: kullanıcıya sorar; onay olmadan diğer cihazı düşürmez.
- Saatin yanında simge (tray): pencere kapatılınca arka planda çalışmaya devam eder; bağlantı durumu simgede görünür.
- İsteğe bağlı: Windows açılışında başlat.
- Çıktı: tek `.exe` (PyInstaller).

## Hedef dışı (v1'de yok, sonra eklenebilir)
- 5 GHz modem radarı, hız testi, DNS yönetimi, temalar, çoklu hesap.

## Anti-hedefler (çalışsa bile başarısızlık sayılır)
- Portala art arda/paralel istek yağdırmak ("zorlama" modu).
- Yurt içerik filtresini aşmaya yönelik herhangi bir özellik (VPN/WARP vb.).
- Şifrenin log'a, ekrana veya düz dosyaya yazılması; wifi.gsb.gov.tr dışında bir yere gönderilmesi.
- Kullanıcıya sormadan başka cihazın oturumunu kapatmak.

## Kısıtlar
- Windows 10/11, Python 3.11+.
- Portal yalnız yurt ağından erişilebilir: geliştirme ortamından (Claude) portala ulaşılamaz.
  Giriş formunun yapısı kullanıcının bilgisayarında tarayıcı geliştirici araçlarıyla çıkarılacak.
- Kullanıcı Python'a yeni; kod okunaklı, Türkçe açıklamalı ve küçük modüllere bölünmüş olmalı.

## Yaklaşımlar
1. **Python + CustomTkinter pencereli program → .exe** — SEÇİLDİ. Derdi tam çözer, makul sürede biter,
   öğrenmesi kolay, genişletilebilir, CV değeri iyi. Görsel olarak Electron kadar şık değil.
2. Arka planda sessiz script — en hızlısı ama kota/durum görünmez, hata ayıklaması zor, CV değeri düşük.
3. Electron/Tauri — en şık arayüz ama çok daha uzun, ağır, fazladan teknoloji öğrenimi.
Kullanıcı 1'i seçti.

## Kullanıcının kararları
- Platform: bilgisayar (Windows). Yaklaşım 1.

## Claude'un kararları (kullanıcı düzeltebilir)
- Kütüphaneler: `requests` (HTTP oturumu), `beautifulsoup4` (form/kota ayrıştırma),
  `customtkinter` (arayüz), `pystray` + `Pillow` (tray simgesi), `keyring` (şifre), `pyinstaller` (exe).
- İnternet kontrolü: `http://www.msftconnecttest.com/connecttest.txt` içeriği beklenen metin mi
  (yönlendirme varsa = portal arkasındayız).
- Yapı:
  - `portal.py` — giriş, oturum durumu, kota okuma, başka-cihaz tespiti (arayüzden bağımsız, test edilebilir)
  - `baglanti.py` — internet kontrolü + yeniden bağlanma döngüsü (arka plan iş parçacığı)
  - `ayarlar.py` — kullanıcı adı (JSON, %APPDATA%\KYKBaglan) + şifre (keyring)
  - `arayuz.py` — pencere ve tray
  - `main.py` — giriş noktası
- Testler: portal ayrıştırma, kullanıcının kaydettiği (şifresi silinmiş) gerçek sayfa örnekleriyle pytest.

## Kurucuya bırakılan / açık
- **Keşif adımı (ilk iş):** kullanıcı yurt ağında wifi.gsb.gov.tr'yi açıp Geliştirici Araçları > Ağ
  sekmesinde girişi kaydeder; giriş sayfası HTML'i, POST adresi, alan adları (gizli alanlar/ViewState dahil),
  başarılı giriş sonrası sayfa ve "başka cihaz" uyarısı sayfası (şifre çıkarılmış) paylaşılır.
  Giriş ve kota mantığı bu örneklere göre yazılır.
- Kota bilgisinin hangi sayfada/biçimde olduğu keşifte netleşir.
