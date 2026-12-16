# KYK Bağlan Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** GSB giriş sayfasını beklemeden yurt Wi-Fi'sine giriş yapan, kotayı gösteren ve kopunca kendisi yeniden bağlanan Windows programı.

**Architecture:** Arayüzden bağımsız çekirdek (`kyk_baglan/portal.py`, `internet.py`, `baglayici.py`, `ayarlar.py`) pytest ile test edilir; CustomTkinter penceresi ve pystray simgesi (`arayuz.py`) çekirdeği arka plan iş parçacığında çalıştırır. Portal giriş/kota mantığı, kullanıcının yurtta kaydettiği gerçek sayfa örneklerinden (fixture) türetilir.

**Tech Stack:** Python 3.11+, requests, beautifulsoup4, customtkinter, pystray, Pillow, keyring, pytest, pyinstaller.

**Spec:** `docs/specs/2026-12-16-kyk-baglan-design.md`

## Global Constraints

- Windows 10/11, Python 3.11+.
- Kimlik bilgisi yalnız `https://wifi.gsb.gov.tr` alan adına gönderilir; başka hiçbir adrese değil.
- Şifre yalnız keyring'de (servis adı `KYKBaglan`); log'a, ekrana, JSON'a asla yazılmaz.
- Kullanıcı adı ve ayarlar: `%APPDATA%\KYKBaglan\ayarlar.json`.
- Yeniden deneme aralıkları: 15 sn → 30 sn → 60 sn → 120 sn (üst sınır 120 sn); aynı anda tek istek, paralel istek yok.
- İnternet kontrolü: her 30 sn; `http://www.msftconnecttest.com/connecttest.txt` gövdesi tam olarak `Microsoft Connect Test` ise internet var.
- Başka cihaz oturumu kullanıcı onayı olmadan kapatılmaz.
- Kod içi açıklamalar ve arayüz metinleri Türkçe.

## Review Focus

1. **Hatalı şifre:** program sonsuza dek denememeli (hesap kilitlenebilir) — `HATALI_SIFRE` sonrası otomatik deneme durur, kullanıcı şifreyi düzeltene kadar bekler. (Task 5)
2. **Portal cevap vermiyor / zaman aşımı:** donma yok; her istek 10 sn timeout, sonuç `CEVAP_YOK`, sonraki deneme bekleme sırasına göre. (Task 3, 5)
3. **Yurt dışı ağ (evde, telefondan paylaşım):** internet varsa portala hiç istek atılmaz; internet yok ve yönlendirme GSB'ye değilse şifre gönderilmez. (Task 2, 3)
4. **Portal sayfası değişmiş:** beklenen form bulunamazsa çökme değil, `FORM_BULUNAMADI` ve anlaşılır mesaj. (Task 3)
5. **Wi-Fi kapalı / ağ yok:** `YOK` durumu, bağlantı hatası istisnası dışarı sızmaz. (Task 2)

---

### Task 0: Keşif (kullanıcıyla, yurt ağında — kod yok)

**Files:**
- Create: `tests/fixtures/giris_sayfasi.html`, `tests/fixtures/giris_basarili.html`, `tests/fixtures/hatali_sifre.html`, `tests/fixtures/baska_cihaz.html` (bulunabilirse), `tests/fixtures/istek.md`

- [ ] **Step 1:** Kullanıcı Chrome'da http://wifi.gsb.gov.tr açar, F12 > Network > "Preserve log" işaretli, giriş yapar.
- [ ] **Step 2:** `istek.md`'ye yazılır: giriş POST adresi, form alan adları (gizli alanlar/ViewState dahil), yönlendirme zinciri, kota bilgisinin göründüğü sayfa adresi, "başka cihaz" uyarısındaki buton/istek.
- [ ] **Step 3:** Sayfalar "Farklı kaydet (Yalnızca HTML)" ile kaydedilir; şifre, TC no, ad-soyad ve oturum çerezleri `XXXX` ile değiştirilir. Claude teslim almadan önce kontrol eder.
- [ ] **Step 4:** Bu bulgularla Task 3–4'teki seçiciler (selector) ve alan adları kesinleşir; plan gerekirse güncellenir.

### Task 1: Proje iskeleti + ayarlar

**Files:**
- Create: `requirements.txt`, `kyk_baglan/__init__.py`, `kyk_baglan/ayarlar.py`, `tests/test_ayarlar.py`

**Interfaces:**
- Produces: `Ayarlar` dataclass (`kullanici_adi: str = ""`, `acilista_baslat: bool = False`); `ayarlari_yukle(klasor: Path) -> Ayarlar`; `ayarlari_kaydet(ayarlar: Ayarlar, klasor: Path) -> None`; `sifre_kaydet(kullanici: str, sifre: str) -> None`; `sifre_oku(kullanici: str) -> str | None`.

- [ ] **Step 1:** Testler: `test_kaydet_yukle_ayni` (gidiş-dönüş eşit), `test_dosya_yoksa_varsayilan`, `test_bozuk_json_varsayilan`, `test_json_da_sifre_yok` (kaydedilen dosya metninde şifre geçmez), `test_sifre_keyring` (keyring bellek-içi sahte arka uçla, servis `KYKBaglan`).
- [ ] **Step 2:** `pytest tests/test_ayarlar.py -v` → FAIL (modül yok).
- [ ] **Step 3:** Uygula. Bozuk JSON → varsayılan `Ayarlar()`.
- [ ] **Step 4:** PASS.
- [ ] **Step 5:** Commit.

### Task 2: İnternet kontrolü

**Files:**
- Create: `kyk_baglan/internet.py`, `tests/test_internet.py`

**Interfaces:**
- Produces: `class AgDurumu(Enum): ONLINE, PORTAL, YOK`; `internet_kontrol(oturum: requests.Session) -> tuple[AgDurumu, str | None]` (ikinci değer: PORTAL ise yönlendirilen URL).

- [ ] **Step 1:** Testler (`unittest.mock` ile `oturum.get` taklidi): gövde `Microsoft Connect Test` → `(ONLINE, None)`; gövde farklı ve son URL `wifi.gsb.gov.tr` içeriyor → `(PORTAL, url)`; `requests.ConnectionError` → `(YOK, None)`; `requests.Timeout` → `(YOK, None)`; gövde farklı, son URL başka alan adı → `(PORTAL, url)` (Task 3 şifre göndermeme kararını verir).
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Uygula; `timeout=10`, `allow_redirects=True`.
- [ ] **Step 4:** PASS. **Step 5:** Commit.

### Task 3: Portal girişi

**Files:**
- Create: `kyk_baglan/portal.py`, `tests/test_portal_giris.py`

**Interfaces:**
- Consumes: Task 0 fixture'ları.
- Produces: `class GirisSonucu(Enum): BASARILI, HATALI_SIFRE, BASKA_CIHAZ, CEVAP_YOK, FORM_BULUNAMADI, GSB_DEGIL`; `PORTAL_ADRESI = "https://wifi.gsb.gov.tr"`; `formu_ayristir(html: str) -> dict[str, str]` (gizli alanlar dahil, kullanıcı/şifre alanları hariç); `giris_yap(oturum: requests.Session, kullanici: str, sifre: str) -> GirisSonucu`; `sonucu_belirle(html: str) -> GirisSonucu`.

- [ ] **Step 1:** Testler: `formu_ayristir(giris_sayfasi.html)` Task 0'da bulunan gizli alanların hepsini içerir; `sonucu_belirle` üç fixture için `BASARILI` / `HATALI_SIFRE` / `BASKA_CIHAZ`; form içermeyen HTML → `FORM_BULUNAMADI`; `giris_yap` GET timeout → `CEVAP_YOK`; `giris_yap` POST'u yalnız `PORTAL_ADRESI` ile başlayan URL'ye atar (mock ile kontrol) ve form action başka alan adıysa `GSB_DEGIL` döner, POST atmaz.
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Uygula: GET giriş sayfası → ayrıştır → alanlara kullanıcı/şifre ekle → POST (timeout 10) → `sonucu_belirle`. Seçiciler Task 0'dan.
- [ ] **Step 4:** PASS. **Step 5:** Commit.

### Task 4: Kota okuma + başka cihazı kapatma

**Files:**
- Modify: `kyk_baglan/portal.py`
- Create: `tests/test_portal_kota.py`

**Interfaces:**
- Produces: `Kota` dataclass (`genel_kalan_gb: float | None`, `sosyal_kalan_gb: float | None`, `kalan_gun: int | None`); `kota_ayristir(html: str) -> Kota`; `kota_oku(oturum) -> Kota | None`; `diger_oturumu_kapat(oturum) -> GirisSonucu`.

- [ ] **Step 1:** Testler: `kota_ayristir(giris_basarili.html)` fixture'daki değerleri verir (değerler Task 0'da `istek.md`'ye yazılır); Türkçe ondalık "20,95 GB" → `20.95`; kota alanı olmayan sayfa → tüm alanlar `None`; `diger_oturumu_kapat` Task 0'daki isteği atar ve sonucu `sonucu_belirle` ile döner.
- [ ] **Step 2:** FAIL. **Step 3:** Uygula. **Step 4:** PASS. **Step 5:** Commit.

### Task 5: Yeniden bağlanma döngüsü

**Files:**
- Create: `kyk_baglan/baglayici.py`, `tests/test_baglayici.py`

**Interfaces:**
- Consumes: `internet_kontrol`, `giris_yap`, `kota_oku`, `diger_oturumu_kapat`.
- Produces: `class Baglayici` — `__init__(self, kullanici: str, sifre_getir: Callable[[], str|None], bildir: Callable[[str, Kota|None], None], baska_cihaz_sor: Callable[[], bool], uyu: Callable[[float], None] = time.sleep)`; `tur(self) -> float` (bir kontrol+gerekirse giriş yapar, bir sonraki bekleme saniyesini döner); `simdi_baglan(self) -> None`; `calistir(self, dur: threading.Event) -> None`. Durum metinleri: `"Bağlı"`, `"Bağlanıyor…"`, `"Portal cevap vermiyor"`, `"Hatalı şifre"`, `"Başka cihaz bağlı"`, `"İnternet yok"`.

- [ ] **Step 1:** Testler (internet/portal fonksiyonları taklit): ONLINE → bekleme 30; art arda `CEVAP_YOK` → beklemeler 15, 30, 60, 120, 120; başarıdan sonra sıra 15'e sıfırlanır; `HATALI_SIFRE` → `bildir("Hatalı şifre")` ve sonraki `tur` portala istek atmaz, ta ki `simdi_baglan` çağrılana kadar; `BASKA_CIHAZ` + `baska_cihaz_sor` False → `diger_oturumu_kapat` çağrılmaz; True → çağrılır; ONLINE iken `giris_yap` hiç çağrılmaz; aynı anda iki `tur` çalışmaz (kilit).
- [ ] **Step 2:** FAIL. **Step 3:** Uygula (`threading.Lock`). **Step 4:** PASS. **Step 5:** Commit.

### Task 6: Pencere ve tray simgesi

**Files:**
- Create: `kyk_baglan/arayuz.py`, `main.py`, `assets/simge.png`

**Interfaces:**
- Consumes: `Baglayici`, `ayarlar` fonksiyonları.

- [ ] **Step 1:** Pencere: başlık "KYK Bağlan", büyük "Bağlan" butonu (`simdi_baglan`), durum yazısı, kota kartı (genel / sosyal / kalan gün, `None` → "—"), "Hesap" butonu (kullanıcı adı + şifre girişi, şifre alanı `show="•"`), "Açılışta başlat" anahtarı.
- [ ] **Step 2:** `Baglayici.calistir` ayrı iş parçacığında; arayüz güncellemeleri `after()` ile ana iş parçacığında.
- [ ] **Step 3:** Pencere kapatılınca gizlenir; tray menüsü: Göster / Şimdi bağlan / Çıkış. Simge rengi: yeşil Bağlı, sarı Bağlanıyor, kırmızı diğerleri.
- [ ] **Step 4:** Başka cihaz sorusu `messagebox.askyesno` ile.
- [ ] **Step 5:** Elle doğrulama (kullanıcının bilgisayarında, yurtta): ilk açılışta hesap sorar; Bağlan → "Bağlı" ve kota görünür; Wi-Fi'yi kapat-aç → kendiliğinden yeniden bağlanır. Commit.

### Task 7: Açılışta başlatma + .exe

**Files:**
- Create: `kyk_baglan/acilis.py`, `tests/test_acilis.py`, `build.ps1`, `README.md`

**Interfaces:**
- Produces: `acilista_baslat(etkin: bool, exe_yolu: str) -> None` (HKCU\Software\Microsoft\Windows\CurrentVersion\Run, değer adı `KYKBaglan`).

- [ ] **Step 1:** Test: `winreg` taklidiyle etkin → `SetValueEx("KYKBaglan", …, exe_yolu)`, devre dışı → `DeleteValue`; değer yokken silmek hata vermez.
- [ ] **Step 2:** FAIL → uygula → PASS.
- [ ] **Step 3:** `build.ps1`: `pyinstaller --onefile --windowed --name KYKBaglan --icon assets\simge.ico main.py`.
- [ ] **Step 4:** README: kurulum, kullanım, gizlilik (şifre nerede saklanır), bilinen sınırlar (portal yoğunken).
- [ ] **Step 5:** Kullanıcının bilgisayarında `.exe` çalıştırılıp Task 6 Step 5 kontrolleri tekrarlanır. Commit.
