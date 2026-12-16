"""Task 4: kota okuma ve başka cihazı kapatma."""
from pathlib import Path

import pytest
import requests
from sahte_oturum import Cevap, SahteOturum
from test_portal_giris import BASKA_CIHAZ_HTML, GIRIS_HTML

from kyk_baglan.portal import (
    ANA_SAYFA, GIRIS_ADRESI, GIRIS_SAYFASI, GirisSonucu, Kota,
    diger_oturumu_kapat, giris_yap, kota_ayristir, kota_oku, sayi_oku,
)

BASARILI_HTML = (Path(__file__).parent / "fixtures" / "giris_basarili.html").read_text(encoding="utf-8")
KOK = "https://wifi.gsb.gov.tr/"


def test_kota_gercek_sayfadan():
    # Yurtta kaydedilen sayfa: Total 32097.18 MB, Social Media 5102.38 MB, "15 Day 6 h 50 m 4 s"
    kota = kota_ayristir(BASARILI_HTML)
    assert kota.genel_kalan_gb == pytest.approx(32097.18 / 1024)
    assert kota.sosyal_kalan_gb == pytest.approx(5102.38 / 1024)
    assert kota.kalan_gun == 15


@pytest.mark.parametrize("metin, beklenen", [
    ("5102.38", 5102.38), ("20,95", 20.95), ("1.234,5", 1234.5), ("1,234.5", 1234.5),
    (" 32768.0 MB ", 32768.0), ("", None), ("yok", None),
])
def test_sayi_oku(metin, beklenen):
    assert sayi_oku(metin) == beklenen


def test_turkce_etiketler():
    html = """<table>
    <tr><td>Paket Tipi:</td><td>Toplam</td></tr>
    <tr><td>Toplam Kota (MB):</td><td>32768,0</td></tr>
    <tr><td>Toplam Kalan Kota (MB):</td><td>21452,8</td></tr>
    <tr><td>Kalan Kota Zamanı:</td><td>3 Gün 2 s 10 dk 5 sn</td></tr>
    <tr><td>Paket Tipi:</td><td>Sosyal Medya</td></tr>
    <tr><td>Toplam Kalan Kota (MB):</td><td>1024,0</td></tr>
    </table>"""
    assert kota_ayristir(html) == Kota(genel_kalan_gb=pytest.approx(20.95), sosyal_kalan_gb=1.0, kalan_gun=3)


def test_kota_yoksa_hepsi_none():
    assert kota_ayristir("<html><body>yok</body></html>") == Kota()


def test_kota_oku_bagliyken():
    oturum = SahteOturum(Cevap(BASARILI_HTML, ANA_SAYFA))
    assert kota_oku(oturum).kalan_gun == 15
    assert oturum.cagrilar[0][1] == ANA_SAYFA


def test_kota_oku_bagli_degilken_none():
    assert kota_oku(SahteOturum(Cevap(GIRIS_HTML, GIRIS_SAYFASI))) is None
    assert kota_oku(SahteOturum(requests.Timeout())) is None
    assert kota_oku(SahteOturum(Cevap(BASARILI_HTML, "https://kotu.com/"))) is None


def _baska_cihaza_takilmis_oturum(*sonrakiler):
    oturum = SahteOturum(
        Cevap(GIRIS_HTML, GIRIS_SAYFASI),
        Cevap(BASKA_CIHAZ_HTML, KOK + "maksimumCihazHakkiDolu.html"),
        *sonrakiler,
    )
    assert giris_yap(oturum, "u", "s") is GirisSonucu.BASKA_CIHAZ
    return oturum


def test_diger_oturumu_kapat_istegi_ve_basari():
    oturum = _baska_cihaza_takilmis_oturum(
        Cevap('<?xml version="1.0"?><partial-response></partial-response>', KOK + "maksimumCihazHakkiDolu.html"),
        Cevap(BASARILI_HTML, ANA_SAYFA),
    )
    assert diger_oturumu_kapat(oturum) is GirisSonucu.BASARILI

    yontem, url, kw = oturum.cagrilar[2]
    assert (yontem, url) == ("POST", "https://wifi.gsb.gov.tr/maksimumCihazHakkiDolu.html")
    assert kw["data"]["javax.faces.source"] == "maxForm:sonlandir"
    assert kw["data"]["javax.faces.partial.ajax"] == "true"
    assert kw["data"]["javax.faces.ViewState"] == "123:456"
    assert kw["headers"]["Faces-Request"] == "partial/ajax"
    assert "j_password" not in kw["data"]  # şifre burada gönderilmez


def test_diger_oturum_kapandi_ama_giris_gerekiyorsa_cevap_yok():
    # Diğer cihaz düştü, bu cihaz henüz girmedi: bir sonraki turda normal giriş yapılır.
    # HATALI_SIFRE dönmemeli (dönerse program otomatik denemeyi durdururdu).
    oturum = _baska_cihaza_takilmis_oturum(Cevap("", KOK), Cevap(GIRIS_HTML, GIRIS_SAYFASI))
    assert diger_oturumu_kapat(oturum) is GirisSonucu.CEVAP_YOK


def test_once_baska_cihaz_sayfasi_yoksa_istek_atmaz():
    oturum = SahteOturum()
    assert diger_oturumu_kapat(oturum) is GirisSonucu.FORM_BULUNAMADI
    assert oturum.cagrilar == []
