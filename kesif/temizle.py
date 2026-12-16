"""Kaydedilen portal sayfalarından kişisel bilgileri silen yardımcılar.

Silinenler (yerine "XXXX" yazılır):
- şifre ve kullanıcı adı (birebir ve URL/HTML kodlanmış hâlleri)
- ad-soyad (büyük/küçük harf ve Türkçe i/ı/İ/I farkı gözetmeden, tam kelime olarak;
  ayrıca portalın isim/yurt kutuları <span|label class="myinfo"> her durumda)
- 11 haneli numaralar (TC kimlik no, 05xx telefon), e-posta, cep telefonu
- oturum çerezleri (jsessionid vb.) ve uzun gizli değerler (ViewState, token)

`kalan_sorunlar` temizlenmiş metni bir kez daha tarar; bir şey kalmışsa dosya kaydedilmez.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass
from urllib.parse import quote, quote_plus, unquote, unquote_plus, urljoin

from bs4 import BeautifulSoup

GIZLI = "XXXX"

_ON_BIR_HANE = re.compile(r"(?<!\d)\d{11}(?!\d)")
_EPOSTA = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_TELEFON = re.compile(r"(?<!\d)0?5\d{2}[ -]\d{3}[ -]?\d{2}[ -]?\d{2}(?!\d)")
_OTURUM = re.compile(
    r"((?:jsessionid|phpsessid|asp\.net_sessionid|sessionid)=)[^\"'&?#;\s<>]+", re.I
)
_UZUN_DEGER = re.compile(r"""(value\s*=\s*["'])([A-Za-z0-9+/=_:.\-]{40,})(["'])""", re.I)
# GSB ana sayfası ad-soyadı <span class="myinfo">, yurt adını ve son girişi <label class="myinfo">
# içinde gösterir. "myinfosmall" sürüm/uyarı yazısıdır, dokunulmaz.
_ISIM_KUTUSU = re.compile(
    r"""(<(span|label)\b[^>]*class\s*=\s*["'][^"']*\bmyinfo(?![\w-])[^"']*["'][^>]*>)(.*?)(</\2>)""",
    re.I | re.S,
)
_ANAHTAR_KELIME =re.compile(r"kota|GB|MB|gün|cihaz|oturum|çıkış|hata|şifre|parola", re.I)


@dataclass
class Gizliler:
    """Sayfalardan silinecek bilgiler. Yalnız bellekte durur, hiçbir yere yazılmaz."""

    kullanici: str = ""
    sifre: str = ""
    ad_soyad: str = ""

    def ad_parcalari(self) -> list[str]:
        return [p for p in self.ad_soyad.split() if len(p) >= 2]

    def birebirler(self) -> list[tuple[str, str]]:
        """(etiket, değer) çiftleri; etiket hata mesajında değerin yerine gösterilir."""
        return [(e, d) for e, d in (("şifre", self.sifre), ("kullanıcı adı", self.kullanici)) if d]


def _kodlanmis_halleri(deger: str) -> set[str]:
    return {
        deger,
        quote(deger, safe=""),
        quote_plus(deger),
        html.escape(deger),
        html.escape(deger, quote=False),
    }


def _isim_deseni(parca: str) -> re.Pattern[str]:
    """'Işık' için Türkçe harf farklarını yok sayan, tam kelime arayan desen."""
    siniflar = []
    for harf in parca:
        if harf in "iıIİ":
            siniflar.append("[iıIİ]")
        else:
            siniflar.append("[" + re.escape(harf.lower()) + re.escape(harf.upper()) + "]")
    return re.compile(r"(?<!\w)" + "".join(siniflar) + r"(?!\w)")


def temizle(metin: str, gizliler: Gizliler) -> str:
    """Metindeki kişisel bilgileri XXXX ile değiştirir."""
    birebirler = sorted((d for _, d in gizliler.birebirler()), key=len, reverse=True)
    for deger in birebirler:
        for hali in sorted(_kodlanmis_halleri(deger), key=len, reverse=True):
            metin = metin.replace(hali, GIZLI)
    for parca in gizliler.ad_parcalari():
        metin = _isim_deseni(parca).sub(GIZLI, metin)
    metin = _ISIM_KUTUSU.sub(lambda m: m.group(1) + GIZLI + m.group(4), metin)
    metin = _OTURUM.sub(lambda m: m.group(1) + GIZLI, metin)
    metin = _UZUN_DEGER.sub(lambda m: m.group(1) + GIZLI + m.group(3), metin)
    metin = _EPOSTA.sub(GIZLI, metin)
    metin = _ON_BIR_HANE.sub(GIZLI, metin)
    metin = _TELEFON.sub(GIZLI, metin)
    return metin


def kalan_sorunlar(metin: str, gizliler: Gizliler) -> list[str]:
    """Temizlenmiş metinde hâlâ duran bilgilerin TÜRLERİNİ döner (değerlerini değil).

    HTML/URL kodlaması çözülmüş hâline de bakar: '&#304;' gibi yazılmış bir isim
    `temizle`den kaçmış olabilir.
    """
    # Birkaç çözülmüş hâli yan yana: unquote_plus '+' işaretini boşluğa çevirdiği için
    # tek başına yetmez ('+' içeren bir şifreyi kaçırır).
    acik = "\n".join(
        {metin, html.unescape(metin), unquote(metin), html.unescape(unquote_plus(metin)),
         unquote(html.unescape(metin))}
    )
    sorunlar = [etiket for etiket, deger in gizliler.birebirler() if deger in acik]
    if any(_isim_deseni(p).search(acik) for p in gizliler.ad_parcalari()):
        sorunlar.append("ad-soyad")
    if _ON_BIR_HANE.search(acik):
        sorunlar.append("11 haneli numara (TC olabilir)")
    if _EPOSTA.search(acik):
        sorunlar.append("e-posta")
    return sorunlar


def sayfa_ozeti(temiz_html: str, adres: str) -> list[str]:
    """istek.md için Markdown satırları: formlar, alanlar, kota/cihaz ile ilgili metinler.

    YALNIZ temizlenmiş HTML ile çağrılmalı.
    """
    corba = BeautifulSoup(temiz_html, "html.parser")
    baslik = corba.title.get_text(strip=True) if corba.title else "-"
    satirlar = [f"- Adres: `{adres}`", f"- Sayfa başlığı: {baslik}"]

    for no, form in enumerate(corba.find_all("form"), 1):
        hedef = urljoin(adres, form.get("action") or adres)
        satirlar.append(
            f"- Form {no}: id=`{form.get('id')}`, method=`{(form.get('method') or 'get').lower()}`,"
            f" action=`{hedef}`"
        )
        for alan in form.find_all(["input", "select", "textarea", "button"]):
            tur = alan.get("type") or alan.name
            ek = ""
            if tur == "hidden":
                ek = f", değer uzunluğu {len(alan.get('value') or '')}"
            elif tur in ("submit", "button"):
                ek = f", yazı: {alan.get('value') or alan.get_text(strip=True)}"
            satirlar.append(f"  - `{alan.get('name')}` ({tur}{ek})")

    ilgili = []
    for parca in corba.stripped_strings:
        if _ANAHTAR_KELIME.search(parca) and len(parca) < 200 and parca not in ilgili:
            ilgili.append(parca)
    if ilgili:
        satirlar.append("- İlgili metinler (kota / cihaz / hata):")
        satirlar += [f"  - {p}" for p in ilgili[:40]]

    baglantilar = [
        (a.get_text(strip=True), urljoin(adres, a["href"]))
        for a in corba.find_all("a", href=True)
        if _ANAHTAR_KELIME.search(a.get_text() + a["href"])
    ]
    if baglantilar:
        satirlar.append("- İlgili bağlantılar:")
        satirlar += [f"  - {y or '-'} → `{h}`" for y, h in baglantilar[:20]]
    return satirlar
