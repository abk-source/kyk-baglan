# KYK Bağlan

KYK/GSB yurtlarının Wi-Fi'sine (GSBWIFI) **giriş sayfasının açılmasını beklemeden** bağlanan
Windows programı.

Bilgisayarda `wifi.gsb.gov.tr` giriş sayfası çoğu zaman kendiliğinden açılmaz. KYK Bağlan
kullanıcı adı ve şifreyi doğrudan portala gönderir, kalan kotayı gösterir ve bağlantı koptuğunda
kendiliğinden yeniden bağlanır.

> **Durum:** Çalışıyor; yurtta gerçek portalla denendi (portal sürümü 4.0.5).
> "Başka cihaz bağlı" durumu henüz gerçek portalda denenmedi.

## Özellikler

- **Tek tıkla bağlan:** Tarayıcı açmadan doğrudan giriş.
- **Otomatik yeniden bağlanma:** Program 30 saniyede bir internete bakar. Bağlantı koparsa sakin
  aralıklarla yeniden dener (15 → 30 → 60 → 120 sn).
- **Kota kartı:** Kalan genel kota, sosyal medya kotası ve kalan gün; bağlıyken 5 dakikada bir yenilenir.
- **DNS programlarıyla da çalışır:** SplitWire, DNSCrypt, "güvenli DNS" gibi araçlar açıkken
  bilgisayarda giriş sayfası genellikle "Sunucu bulunamadı" der. KYK Bağlan bu durumda yalnızca
  `wifi.gsb.gov.tr` adresini yurdun kendi DNS'ine sorar. Diğer sitelere ve DNS ayarlarınıza dokunmaz.
- **Radar:** Çevredeki GSBWIFI yayıncılarını sinyal gücü ve bandıyla (2,4 / 5 GHz) listeler.
  Daha iyi bir yayıncı varsa söyler. İnterneti hızlandırmaz ve bağlantınızı kendisi değiştirmez.
  Her satırdaki **Bağlan** düğmesi (deneysel) o yayıncıya geçmeyi dener. Geçiş sırasında internet
  birkaç saniye kopar. Bazı Wi-Fi kartları (ör. MediaTek MT7921) bu isteği uygulamaz; o zaman
  program geçişin olmadığını açıkça söyler.
- **Başka cihaz bağlıysa sorar:** Onayınız olmadan diğer cihazın bağlantısını kesmez.
- **Saatin yanında simge:** Pencere kapatılınca arka planda çalışmaya devam eder. Simge yeşilse
  bağlı, sarıysa bağlanıyor, kırmızıysa bir sorun var demektir.
- **Windows açılışında başlatma** (isteğe bağlı).

## Kurulum ve kullanım

### Hazır .exe ile (Python gerekmez)
1. Bu sayfanın sağındaki **Releases** bölümünden en son sürümün `KYKBaglan.exe` dosyasını indirin.
2. Çalıştırın. Windows SmartScreen "Windows bilgisayarınızı korudu" uyarısı verebilir. Bu,
   imzasız programlarda normaldir: **Ek bilgi → Yine de çalıştır**'a basın.
3. İlk açılışta **Hesap** penceresine TC kimlik numaranızı ve GSB Wi-Fi şifrenizi girip **Kaydet**'e basın.
4. GSBWIFI'ye bağlanın. Program kendiliğinden giriş yapar; yapmazsa **Bağlan**'a basın.

Pencereyi kapatınca program saatin yanında çalışmaya devam eder. Tamamen kapatmak için simgeye
sağ tıklayıp **Çıkış** deyin.

### Kaynak koddan
Python 3.11 veya üstü gerekir.

```powershell
py -m pip install -r requirements.txt
py main.py
```

Ya da klasördeki `.bat` dosyalarına çift tıklayın:

| Dosya | Ne yapar |
|---|---|
| `1_python_kur.bat` | Python 3.12'yi winget ile kurar |
| `2_test_calistir.bat` | Kütüphaneleri kurar, testleri çalıştırır |
| `4_programi_ac.bat` | Programı açar |
| `5_exe_olustur.bat` | `dist\KYKBaglan.exe` dosyasını üretir |

## Gizlilik

- Şifre yalnızca **Windows Kimlik Bilgisi Yöneticisi**'nde saklanır. Hiçbir dosyaya, log'a ya da
  ekrana yazılmaz.
- Kullanıcı adı ve ayarlar `%APPDATA%\KYKBaglan\ayarlar.json` dosyasındadır.
- Pencerede kullanıcı adı (TC) maskelenmiş görünür (`123******01`).
- Kimlik bilgileri yalnızca `https://wifi.gsb.gov.tr` adresine gönderilir. Bağlantının güvenlik
  sertifikası doğrulanamazsa program şifre göndermez.
- Program hiçbir sunucuya kullanım verisi göndermez.

## Bilerek eklenmeyenler

- Portala art arda ya da paralel istek gönderen "zorlama" modları: Portalı yorar ve yurt
  kurallarına takılabilir.
- Yurt içerik filtresini aşan özellikler (VPN, WARP vb.).

## Bilinen sınırlar

- Akşam saatlerinde portal yoğunken giriş gecikebilir. Program bu durumda bekleme süresini
  artırarak sakin aralıklarla yeniden dener.
- Portal sayfası değişirse giriş çalışmayabilir. Program bu durumda "Portal sayfası değişmiş" uyarısı gösterir.

## Geliştirme

```powershell
py -m pytest -q          # testler
.\build.ps1              # .exe üretir (önce testleri çalıştırır)
```

- `kyk_baglan/`: Programın kendisi (ayarlar, internet kontrolü, portal, DNS yedeği, yeniden bağlanma, arayüz).
- `kesif/`: Portal sayfalarını incelemek için tek seferlik araçlar. Kaydedilen sayfalardan kişisel
  bilgileri siler.
- `docs/`: Tasarım, uygulama planı ve portal notları.

## Lisans

[MIT](LICENSE). Bu proje GSB ya da KYK ile bağlantılı değildir; resmî bir uygulama değildir.
