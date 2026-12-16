"""Task 0, adım 1: GSB giriş sayfasını indirir ve inceler. ŞİFRE KULLANMAZ.

Yurt ağındayken proje klasöründe çalıştırın:
    py -m kesif.sayfa_indir

Çıktı:
- tests/fixtures/giris_sayfasi.html (temizlenmiş)
- tests/fixtures/istek.md'ye form özeti (POST adresi, alan adları, gizli alanlar)
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from kesif.temizle import Gizliler, kalan_sorunlar, sayfa_ozeti, temizle
from kyk_baglan import dns_yedek
from kyk_baglan.internet import internet_kontrol
from kyk_baglan.portal import PORTAL_ADRESI

FIXTURE_KLASORU = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
PORTAL_ALAN_ADI = "wifi.gsb.gov.tr"
TARAYICI_KIMLIGI = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
GORUNUR_YAZI_TURLERI = {"text", "email", "tel", "number", ""}


def yeni_oturum() -> requests.Session:
    oturum = requests.Session()
    oturum.headers["User-Agent"] = TARAYICI_KIMLIGI
    return oturum


def gsb_adresi_mi(url: str) -> bool:
    """Şifre yalnız https://wifi.gsb.gov.tr'ye gider. 'wifi.gsb.gov.tr.baska.com' gibi hileler geçmez."""
    parca = urlparse(url)
    return parca.scheme == "https" and parca.hostname == PORTAL_ALAN_ADI


def metni_al(cevap: requests.Response) -> str:
    # Sunucu karakter setini söylemezse requests ISO-8859-1 varsayar; Türkçe harfler bozulur.
    if not cevap.encoding or cevap.encoding.lower() == "iso-8859-1":
        cevap.encoding = cevap.apparent_encoding
    return cevap.text


def giris_sayfasini_al(oturum: requests.Session) -> tuple[str, str]:
    """(html, son_adres) döner. Ağ hatalarını çağırana bırakır."""
    cevap = oturum.get(PORTAL_ADRESI, timeout=10)
    return metni_al(cevap), cevap.url


def giris_formunu_bul(html_metni: str, adres: str) -> dict | None:
    """Şifre alanı olan formu bulur. Yoksa None.

    Dönen sözlük: action, method, alanlar (gizli alanlar + gönder butonu),
    kullanici_alani, sifre_alani, uyarilar (boş değilse giriş denenmemeli).
    """
    corba = BeautifulSoup(html_metni, "html.parser")
    sifre_kutusu = corba.find("input", attrs={"type": "password"})
    if sifre_kutusu is None:
        return None
    form = sifre_kutusu.find_parent("form")
    if form is None:
        return None

    uyarilar = []
    alanlar: dict[str, str] = {}
    yazi_kutulari = []
    gonder_eklendi = False
    for kutu in form.find_all(["input", "button", "select"]):
        ad = kutu.get("name")
        tur = (kutu.get("type") or "").lower()
        if not ad:
            continue
        if kutu.name == "select":
            secili = kutu.find("option", selected=True) or kutu.find("option")
            alanlar[ad] = secili.get("value", "") if secili else ""
        elif tur == "hidden":
            alanlar[ad] = kutu.get("value", "")
        elif tur == "checkbox":
            if kutu.has_attr("checked"):
                alanlar[ad] = kutu.get("value", "on")
        elif tur == "submit" or kutu.name == "button":
            if not gonder_eklendi:
                alanlar[ad] = kutu.get("value", "")
                gonder_eklendi = True
        elif kutu.name == "input" and tur in GORUNUR_YAZI_TURLERI:
            yazi_kutulari.append(ad)

    sifre_kutulari = form.find_all("input", attrs={"type": "password"})
    if len(sifre_kutulari) != 1:
        uyarilar.append(f"Formda {len(sifre_kutulari)} şifre kutusu var; tahmin etmiyorum.")
    if len(yazi_kutulari) != 1:
        uyarilar.append(
            f"Formda {len(yazi_kutulari)} yazı kutusu var ({', '.join(yazi_kutulari) or '-'}); "
            "doğrulama kodu (captcha) olabilir, tahmin etmiyorum."
        )
    return {
        "action": urljoin(adres, form.get("action") or adres),
        "method": (form.get("method") or "get").lower(),
        "alanlar": alanlar,
        "kullanici_alani": yazi_kutulari[0] if yazi_kutulari else None,
        "sifre_alani": sifre_kutusu.get("name"),
        "uyarilar": uyarilar,
    }


def kaydet(dosya_adi: str, metin: str) -> Path:
    FIXTURE_KLASORU.mkdir(parents=True, exist_ok=True)
    yol = FIXTURE_KLASORU / dosya_adi
    yol.write_text(metin, encoding="utf-8")
    return yol


def istek_notu_ekle(baslik: str, satirlar: list[str]) -> Path:
    yol = FIXTURE_KLASORU / "istek.md"
    FIXTURE_KLASORU.mkdir(parents=True, exist_ok=True)
    zaman = datetime.now().strftime("%Y-%m-%d %H:%M")
    with yol.open("a", encoding="utf-8") as dosya:
        dosya.write(f"\n## {baslik} ({zaman})\n\n" + "\n".join(satirlar) + "\n")
    return yol


def main() -> int:
    dns_yedek.kur()
    oturum = yeni_oturum()
    durum, yonlendirme = internet_kontrol(oturum)
    print(f"Ağ durumu: {durum.name}" + (f" (yönlendirme: {yonlendirme})" if yonlendirme else ""))

    try:
        html_metni, adres = giris_sayfasini_al(oturum)
    except requests.RequestException as hata:
        print(f"Portala ulaşılamadı ({type(hata).__name__}). Yurt ağına (GSBWIFI) bağlı mısınız?")
        return 1
    if urlparse(adres).hostname != PORTAL_ALAN_ADI:
        print(f"Beklenmeyen adrese yönlendirildi: {adres}. Kaydetmiyorum.")
        return 1

    gizliler = Gizliler()  # bu adımda şifre yok; yalnız TC/e-posta/çerez desenleri silinir
    temiz = temizle(html_metni, gizliler)
    sorunlar = kalan_sorunlar(temiz, gizliler)
    if sorunlar:
        print("Kaydedilmedi; sayfada hâlâ şunlar var: " + ", ".join(sorunlar))
        return 1
    print(f"Kaydedildi: {kaydet('giris_sayfasi.html', temiz)}")

    satirlar = sayfa_ozeti(temiz, temizle(adres, gizliler))
    form = giris_formunu_bul(temiz, adres)
    if form is None:
        satirlar.append("- **Şifre alanlı form bulunamadı** (sayfa JavaScript ile oluşuyor olabilir).")
        print("Şifre alanlı form bulunamadı. Tarayıcı (F12) yöntemine geçmemiz gerekebilir.")
    else:
        satirlar += [
            f"- Tahmin: kullanıcı alanı `{form['kullanici_alani']}`, şifre alanı `{form['sifre_alani']}`",
            f"- Giriş gönderilecek adres: `{form['action']}` ({form['method'].upper()}),"
            f" GSB https adresi mi: {gsb_adresi_mi(form['action'])}",
        ]
        satirlar += [f"- Uyarı: {u}" for u in form["uyarilar"]]
        print(f"Form bulundu: {form['method'].upper()} {form['action']}")
        for uyari in form["uyarilar"]:
            print(f"Uyarı: {uyari}")
    print(f"Özet yazıldı: {istek_notu_ekle('Giriş sayfası', satirlar)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
