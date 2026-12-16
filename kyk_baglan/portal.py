"""GSB portalı (wifi.gsb.gov.tr) ile konuşan kısım: giriş, kota okuma, başka cihazı kapatma.

Sayfa yapısı Task 0'da yurtta kaydedilen gerçek sayfalardan çıkarıldı (tests/fixtures).
Güvenlik kuralları:
- Şifre yalnız https://wifi.gsb.gov.tr adresine gider; yönlendirme başka yere giderse izlenmez.
- SSL/sertifika doğrulaması asla kapatılmaz; doğrulanamazsa şifre gönderilmez.
- Her istek 10 sn zaman aşımlı, tek tek atılır; tekrar deneme kararı Baglayici'nindir.
- Şifre hiçbir yere yazılmaz ve oturumda saklanmaz.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

PORTAL_ADRESI = "https://wifi.gsb.gov.tr"
PORTAL_ALAN_ADI = "wifi.gsb.gov.tr"
GIRIS_SAYFASI = f"{PORTAL_ADRESI}/login.html"
GIRIS_ADRESI = f"{PORTAL_ADRESI}/j_spring_security_check"
ANA_SAYFA = f"{PORTAL_ADRESI}/index.html"
ZAMAN_ASIMI = 10
EN_FAZLA_YONLENDIRME = 5

_BASKA_CIHAZ_ISARETLERI = (
    "maksimumcihazhakkidolu", "maksimum cihaz hakkı dolu", "maksimum cihaz hakki dolu",
    "maksimum giriş sayısına ulaştınız", "maximum device", "maximum number of",
)
_HATALI_SIFRE_ISARETLERI = (
    "bad credentials", "invalid username or password", "kullanıcı adı veya şifre hatalı",
    "kullanici adi veya sifre hatali", "hatalı şifre", "kimlik doğrulama başarısız",
)
_HATA_ADRESI_ISARETLERI = ("error", "hata", "fail", "denied")
_SONLANDIR_YAZILARI = ("sonlandır", "sonlandir", "end session", "terminate", "disconnect")


class GirisSonucu(Enum):
    BASARILI = "basarili"
    HATALI_SIFRE = "hatali_sifre"
    BASKA_CIHAZ = "baska_cihaz"
    CEVAP_YOK = "cevap_yok"
    FORM_BULUNAMADI = "form_bulunamadi"
    GSB_DEGIL = "gsb_degil"


@dataclass
class Kota:
    genel_kalan_gb: float | None = None
    sosyal_kalan_gb: float | None = None
    kalan_gun: int | None = None


# --- yardımcılar ---------------------------------------------------------------
def gsb_adresi_mi(url: str | None) -> bool:
    """Yalnız https://wifi.gsb.gov.tr ('wifi.gsb.gov.tr.baska.com' gibi hileler geçmez)."""
    parca = urlparse(url or "")
    return parca.scheme == "https" and (parca.hostname or "").lower() == PORTAL_ALAN_ADI


def _metin(cevap) -> str:
    # Sunucu karakter setini söylemezse requests ISO-8859-1 varsayar; Türkçe harfler bozulur.
    if (getattr(cevap, "encoding", None) or "").lower() == "iso-8859-1" and hasattr(cevap, "apparent_encoding"):
        cevap.encoding = cevap.apparent_encoding
    return cevap.text or ""


def _corba(html: str) -> BeautifulSoup:
    return BeautifulSoup(html or "", "html.parser")


def _giris_yapilmis_mi(html: str) -> bool:
    """Ana sayfa yalnız girişten sonra kota formunu ve 'End Session' formunu içerir."""
    corba = _corba(html)
    return bool(corba.find(id="mainPanel:kota") or corba.find(id="servisUpdateForm"))


def _giris_formu(html: str, adres: str) -> tuple[str, dict[str, str], str, str] | None:
    """(hedef_adres, gönderilecek_alanlar, kullanıcı_alanı, şifre_alanı) ya da None."""
    sifre_kutusu = _corba(html).find("input", attrs={"type": "password"})
    form = sifre_kutusu.find_parent("form") if sifre_kutusu else None
    if form is None or not sifre_kutusu.get("name"):
        return None
    kullanici_kutusu = form.find("input", attrs={"type": "text"})
    if kullanici_kutusu is None or not kullanici_kutusu.get("name"):
        return None

    alanlar: dict[str, str] = {}
    for kutu in form.find_all("input", attrs={"type": "hidden"}):
        if kutu.get("name"):
            alanlar[kutu["name"]] = kutu.get("value", "")
    gonder = form.find("input", attrs={"type": "submit"})
    if gonder is not None and gonder.get("name"):
        alanlar[gonder["name"]] = gonder.get("value", "")

    hedef = urljoin(adres, form.get("action") or adres)
    return hedef, alanlar, kullanici_kutusu["name"], sifre_kutusu["name"]


def formu_ayristir(html: str) -> dict[str, str]:
    """Giriş formunda kullanıcı adı ve şifre dışında gönderilecek alanlar."""
    form = _giris_formu(html, GIRIS_SAYFASI)
    return dict(form[1]) if form else {}


def sonucu_belirle(html: str, url: str = "") -> GirisSonucu:
    """Girişten sonra gelen sayfaya bakıp sonucu söyler."""
    kucuk = (html or "").lower()
    if any(i in (url or "").lower() or i in kucuk for i in _BASKA_CIHAZ_ISARETLERI):
        return GirisSonucu.BASKA_CIHAZ
    if _giris_yapilmis_mi(html):
        return GirisSonucu.BASARILI
    if any(i in kucuk for i in _HATALI_SIFRE_ISARETLERI):
        return GirisSonucu.HATALI_SIFRE
    if _giris_formu(html, url or GIRIS_SAYFASI) is not None:
        # Giriş formu geri geldi: şifre kabul edilmedi. Otomatik tekrar denemek hesabı
        # kilitleyebileceği için HATALI_SIFRE sayılır (kullanıcı "Bağlan"a basınca yeniden dener).
        return GirisSonucu.HATALI_SIFRE
    return GirisSonucu.FORM_BULUNAMADI


# --- giriş -----------------------------------------------------------------------
def giris_yap(oturum, kullanici: str, sifre: str) -> GirisSonucu:
    """Giriş sayfasını alır, formu doldurup TEK bir POST gönderir, sonucu döner."""
    try:
        cevap = oturum.get(GIRIS_SAYFASI, timeout=ZAMAN_ASIMI, allow_redirects=True)
    except requests.exceptions.SSLError:
        return GirisSonucu.GSB_DEGIL  # sertifika doğrulanamadı: şifre gönderilmez
    except requests.RequestException:
        return GirisSonucu.CEVAP_YOK
    if not gsb_adresi_mi(cevap.url):
        return GirisSonucu.GSB_DEGIL

    html = _metin(cevap)
    if _giris_yapilmis_mi(html):
        return GirisSonucu.BASARILI  # zaten bağlıyız; şifre göndermeye gerek yok
    form = _giris_formu(html, cevap.url)
    if form is None:
        return GirisSonucu.FORM_BULUNAMADI
    hedef, alanlar, kullanici_alani, sifre_alani = form
    if not gsb_adresi_mi(hedef):
        return GirisSonucu.GSB_DEGIL

    alanlar[kullanici_alani] = kullanici
    alanlar[sifre_alani] = sifre
    try:
        cevap = oturum.post(hedef, data=alanlar, timeout=ZAMAN_ASIMI, allow_redirects=False)
        # Yönlendirmeleri elle, yalnız GET ve yalnız GSB içinde izliyoruz
        for _ in range(EN_FAZLA_YONLENDIRME):
            if not cevap.is_redirect:
                break
            sonraki = urljoin(cevap.url or hedef, cevap.headers.get("Location", ""))
            if not gsb_adresi_mi(sonraki):
                return GirisSonucu.GSB_DEGIL
            if any(i in sonraki.lower() for i in _BASKA_CIHAZ_ISARETLERI):
                pass  # sayfayı alıp sonlandırma formunu okuyacağız
            elif any(i in sonraki.lower() for i in _HATA_ADRESI_ISARETLERI):
                return GirisSonucu.HATALI_SIFRE
            cevap = oturum.get(sonraki, timeout=ZAMAN_ASIMI, allow_redirects=False)
    except requests.exceptions.SSLError:
        return GirisSonucu.GSB_DEGIL
    except requests.RequestException:
        return GirisSonucu.CEVAP_YOK
    finally:
        alanlar.clear()  # şifre bu sözlükte daha fazla durmasın

    html = _metin(cevap)
    sonuc = sonucu_belirle(html, cevap.url)
    # Başka cihaz sayfası, onay gelirse diger_oturumu_kapat için oturumda tutulur (şifre değil)
    oturum.kyk_baska_cihaz_sayfasi = (html, cevap.url) if sonuc is GirisSonucu.BASKA_CIHAZ else None
    return sonuc


# --- kota ------------------------------------------------------------------------
def sayi_oku(metin: str) -> float | None:
    """'5102.38', '20,95', '1.234,5', '1,234.5', '32768.0 MB' -> float. Okunamazsa None."""
    s = re.sub(r"[^\d.,]", "", metin or "")
    if not s:
        return None
    if "," in s and "." in s:
        # Sondaki ayraç ondalık ayracıdır
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _etiket(metin: str) -> str:
    return " ".join(metin.replace("İ", "i").replace("I", "ı").lower().split()).rstrip(":").strip()


def kota_ayristir(html: str) -> Kota:
    """Ana sayfadaki paket tablolarından kalan kotayı (GB) ve kalan günü okur.

    Sayfada her paket için 'Package Type / Paket Tipi' satırıyla başlayan etiket–değer
    satırları var; değerler MB cinsinden.
    """
    paketler: list[dict] = []
    for satir in _corba(html).find_all("tr"):
        hucreler = satir.find_all("td", recursive=False)
        if len(hucreler) != 2:
            continue
        etiket = _etiket(hucreler[0].get_text(" ", strip=True))
        deger = hucreler[1].get_text(" ", strip=True)
        if etiket in ("package type", "paket tipi"):
            paketler.append({"tur": _etiket(deger)})
        elif not paketler:
            continue
        elif "remaining quota (mb)" in etiket or "kalan kota (mb)" in etiket:
            paketler[-1]["kalan_mb"] = sayi_oku(deger)
        elif "remaining quota time" in etiket or "kalan kota zaman" in etiket:
            gun = re.search(r"(\d+)\s*(?:day|gün|gun)", deger, re.I)
            paketler[-1]["gun"] = int(gun.group(1)) if gun else None

    genel = sosyal = None
    for paket in paketler:
        if "sosyal" in paket["tur"] or "social" in paket["tur"]:
            sosyal = sosyal or paket
        elif genel is None:
            genel = paket

    def gb(paket):
        mb = paket.get("kalan_mb") if paket else None
        return None if mb is None else mb / 1024

    kaynak = genel or sosyal or {}
    return Kota(genel_kalan_gb=gb(genel), sosyal_kalan_gb=gb(sosyal), kalan_gun=kaynak.get("gun"))


def kota_oku(oturum) -> Kota | None:
    """Ana sayfayı alıp kotayı okur. Bağlı değilsek ya da hata olursa None."""
    try:
        cevap = oturum.get(ANA_SAYFA, timeout=ZAMAN_ASIMI, allow_redirects=True)
    except requests.RequestException:
        return None
    if not gsb_adresi_mi(cevap.url):
        return None
    html = _metin(cevap)
    return kota_ayristir(html) if _giris_yapilmis_mi(html) else None


# --- başka cihaz -----------------------------------------------------------------
def _sonlandirma_istegi(html: str, adres: str) -> tuple[str, dict[str, str]] | None:
    """'Başka cihaz' sayfasındaki 'Sonlandır' butonu için PrimeFaces AJAX isteği."""
    for form in _corba(html).find_all("form"):
        for buton in form.find_all(["button", "input"]):
            yazi = (buton.get_text(" ", strip=True) or buton.get("value") or "").lower()
            buton_id = buton.get("id") or buton.get("name")
            if not buton_id or not any(s in yazi for s in _SONLANDIR_YAZILARI):
                continue
            form_adi = form.get("id") or form.get("name") or ""
            veri = {
                k["name"]: k.get("value", "")
                for k in form.find_all("input", attrs={"type": "hidden"}) if k.get("name")
            }
            veri.update({
                "javax.faces.partial.ajax": "true",
                "javax.faces.source": buton_id,
                "javax.faces.partial.execute": "@all",
                "javax.faces.partial.render": "@all",
                buton.get("name") or buton_id: buton.get("name") or buton_id,
            })
            if form_adi:
                veri.setdefault(form_adi, form_adi)
            return urljoin(adres, form.get("action") or adres), veri
    return None


def diger_oturumu_kapat(oturum) -> GirisSonucu:
    """Kullanıcı onay verdikten sonra çağrılır: diğer cihazın oturumunu sonlandırır.

    Not: 'Başka cihaz' sayfası yurtta henüz kaydedilmedi; istek GSB Pulse notlarına göre
    kuruldu (docs/portal-on-bilgi.md). Gerçek sayfa kaydedilince test güncellenmeli.
    """
    kayit = getattr(oturum, "kyk_baska_cihaz_sayfasi", None)
    istek = _sonlandirma_istegi(*kayit) if kayit else None
    if istek is None:
        return GirisSonucu.FORM_BULUNAMADI
    hedef, veri = istek
    if not gsb_adresi_mi(hedef):
        return GirisSonucu.GSB_DEGIL

    try:
        oturum.post(
            hedef, data=veri, timeout=ZAMAN_ASIMI, allow_redirects=False,
            headers={"Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest"},
        )
        cevap = oturum.get(ANA_SAYFA, timeout=ZAMAN_ASIMI, allow_redirects=True)
    except requests.exceptions.SSLError:
        return GirisSonucu.GSB_DEGIL
    except requests.RequestException:
        return GirisSonucu.CEVAP_YOK
    finally:
        oturum.kyk_baska_cihaz_sayfasi = None

    if gsb_adresi_mi(cevap.url) and _giris_yapilmis_mi(_metin(cevap)):
        return GirisSonucu.BASARILI
    # Diğer cihaz düştü ama bu cihaz henüz girmedi: Baglayici kısa bir beklemeden sonra
    # normal giriş yapar. (HATALI_SIFRE dönmek otomatik denemeyi yanlışlıkla durdururdu.)
    return GirisSonucu.CEVAP_YOK
