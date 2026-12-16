# KYK Bağlan

KYK/GSB yurtlarının Wi-Fi'sine (GSBWIFI) **giriş sayfasının açılmasını beklemeden** bağlanan
Windows programı.

Bilgisayarda `wifi.gsb.gov.tr` giriş sayfası çoğu zaman kendiliğinden açılmaz. KYK Bağlan
kullanıcı adı ve şifreyi doğrudan portala gönderir, kalan kotayı gösterir ve bağlantı koptuğunda
kendiliğinden yeniden bağlanır.

> **Durum:** Geliştiriliyor. Pencere, simge, otomatik yeniden bağlanma ve açılışta başlatma hazır.
> Portala giriş ve kota okuma, yurtta gerçek portal sayfaları incelendikten sonra eklenecek.

## Özellikler

- **Tek tıkla bağlan:** Tarayıcı açmadan doğrudan giriş.
- **Otomatik yeniden bağlanma:** Program 30 saniyede bir internete bakar. Bağlantı koparsa sakin
  aralıklarla yeniden dener (15 → 30 → 60 → 120 sn).
- **Kota kartı:** Kalan genel kota, sosyal medya kotası ve kalan gün.
- **Başka cihaz bağlıysa sorar:** Onayınız olmadan diğer cihazın bağlantısını kesmez.
- **Saatin yanında simge:** Pencere kapatılınca arka planda çalışmaya devam eder. Simge yeşilse
  bağlı, sarıysa bağlanıyor, kırmızıysa bir sorun var demektir.
- **Windows açılışında başlatma** (isteğe bağlı).

## Kurulum ve kullanım

### Hazır .exe ile
1. `KYKBaglan.exe` dosyasını çalıştırın.
2. İlk açılışta **Hesap** penceresine TC kimlik numaranızı ve GSB Wi-Fi şifrenizi girin.
3. GSBWIFI ağına bağlanıp **Bağlan**'a basın.

Windows SmartScreen "tanınmayan uygulama" uyarısı verebilir; bu, imzasız programlarda normaldir.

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

- `kyk_baglan/`: Programın kendisi (ayarlar, internet kontrolü, portal, yeniden bağlanma, arayüz).
- `kesif/`: Portal sayfalarını incelemek için tek seferlik araçlar. Kaydedilen sayfalardan kişisel
  bilgileri siler.
- `docs/`: Tasarım, uygulama planı ve portal notları.

## Lisans

[MIT](LICENSE). Bu proje GSB ya da KYK ile bağlantılı değildir; resmî bir uygulama değildir.
