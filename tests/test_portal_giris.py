"""Task 3: portal girişi. Gerçek sayfalar tests/fixtures'ta (Task 0'da yurtta kaydedildi)."""
from pathlib import Path

import pytest
import requests
from sahte_oturum import Cevap, SahteOturum

from kyk_baglan.portal import GIRIS_ADRESI, GIRIS_SAYFASI, GirisSonucu, formu_ayristir, giris_yap, sonucu_belirle

FIXTURE = Path(__file__).parent / "fixtures"
GIRIS_HTML = (FIXTURE / "giris_sayfasi.html").read_text(encoding="utf-8")
BASARILI_HTML = (FIXTURE / "giris_basarili.html").read_text(encoding="utf-8")
KOK = "https://wifi.gsb.gov.tr/"

# "Başka cihaz" sayfası henüz yurtta kaydedilmedi; GSB Pulse notlarına göre küçük bir örnek
BASKA_CIHAZ_HTML = """<html><body><span>Maksimum Cihaz Hakkı Dolu</span>
<form id="maxForm" name="maxForm" method="post" action="/maksimumCihazHakkiDolu.html">
<input type="hidden" name="maxForm" value="maxForm" />
<button id="maxForm:sonlandir" name="maxForm:sonlandir" type="submit">Oturumu Sonlandır</button>
<input type="hidden" name="javax.faces.ViewState" value="123:456" />
</form></body></html>"""


def test_formu_ayristir_gercek_sayfa():
    # Kullanıcı/şifre alanları hariç gönderilecek alanlar
    assert formu_ayristir(GIRIS_HTML) == {"submit": "Login"}


def test_sonucu_belirle_gercek_basarili_sayfa():
    assert sonucu_belirle(BASARILI_HTML, KOK) is GirisSonucu.BASARILI


def test_sonucu_belirle_baska_cihaz():
    assert sonucu_belirle(BASKA_CIHAZ_HTML, KOK) is GirisSonucu.BASKA_CIHAZ
    assert sonucu_belirle("", KOK + "maksimumCihazHakkiDolu.html") is GirisSonucu.BASKA_CIHAZ


def test_sonucu_belirle_hatali_sifre():
    assert sonucu_belirle("<html>Bad credentials</html>", KOK) is GirisSonucu.HATALI_SIFRE
    # Giriş formu geri geldiyse şifre kabul edilmemiştir (tekrar denemek hesabı kilitleyebilir)
    assert sonucu_belirle(GIRIS_HTML, KOK + "login.html") is GirisSonucu.HATALI_SIFRE


def test_sonucu_belirle_tanimsiz_sayfa():
    assert sonucu_belirle("<html><body>bakımdayız</body></html>", KOK) is GirisSonucu.FORM_BULUNAMADI


def test_giris_yap_basarili_akis():
    oturum = SahteOturum(
        Cevap(GIRIS_HTML, GIRIS_SAYFASI),
        Cevap("", GIRIS_ADRESI, 302, {"Location": "/"}),
        Cevap(BASARILI_HTML, KOK),
    )
    assert giris_yap(oturum, "12345678901", "gizli") is GirisSonucu.BASARILI

    (_, post_url, post_kw), = oturum.postlar()
    assert post_url == "https://wifi.gsb.gov.tr/j_spring_security_check"
    assert post_kw["timeout"] == 10
    assert post_kw["allow_redirects"] is False
    # Yönlendirme yalnız GET ile izlenir; şifre ikinci kez gitmez
    assert [c[0] for c in oturum.cagrilar] == ["GET", "POST", "GET"]


def test_giris_yap_alanlari_dogru_gonderir():
    oturum = SahteOturum(Cevap(GIRIS_HTML, GIRIS_SAYFASI), Cevap(BASARILI_HTML, GIRIS_ADRESI))
    gonderilen = {}
    asil_post = oturum.post

    def kaydeden_post(url, **kw):
        gonderilen.update(kw["data"])  # giris_yap veriyi sonra temizler; kopyasını al
        return asil_post(url, **kw)

    oturum.post = kaydeden_post
    giris_yap(oturum, "12345678901", "gizli")
    assert gonderilen == {"j_username": "12345678901", "j_password": "gizli", "submit": "Login"}


def test_giris_yap_hic_verify_false_kullanmaz():
    oturum = SahteOturum(Cevap(GIRIS_HTML, GIRIS_SAYFASI), Cevap(BASARILI_HTML, GIRIS_ADRESI))
    giris_yap(oturum, "u", "s")
    assert all(kw.get("verify", True) is True for _, _, kw in oturum.cagrilar)


def test_zaten_bagliysa_sifre_gondermez():
    oturum = SahteOturum(Cevap(BASARILI_HTML, KOK))
    assert giris_yap(oturum, "u", "s") is GirisSonucu.BASARILI
    assert oturum.postlar() == []


@pytest.mark.parametrize("hata", [requests.Timeout(), requests.ConnectionError()])
def test_get_zaman_asimi_cevap_yok(hata):
    oturum = SahteOturum(hata)
    assert giris_yap(oturum, "u", "s") is GirisSonucu.CEVAP_YOK
    assert oturum.postlar() == []


def test_ssl_hatasinda_sifre_gondermez():
    oturum = SahteOturum(requests.exceptions.SSLError())
    assert giris_yap(oturum, "u", "s") is GirisSonucu.GSB_DEGIL
    assert oturum.postlar() == []


def test_baska_alan_adina_yonlendirilirse_sifre_gondermez():
    oturum = SahteOturum(Cevap(GIRIS_HTML, "https://wifi.gsb.gov.tr.kotu.com/login.html"))
    assert giris_yap(oturum, "u", "s") is GirisSonucu.GSB_DEGIL
    assert oturum.postlar() == []


def test_form_baska_adrese_gidiyorsa_sifre_gondermez():
    kotu = GIRIS_HTML.replace('action="/j_spring_security_check"', 'action="https://kotu.com/al"')
    oturum = SahteOturum(Cevap(kotu, GIRIS_SAYFASI))
    assert giris_yap(oturum, "u", "s") is GirisSonucu.GSB_DEGIL
    assert oturum.postlar() == []


def test_form_yoksa_form_bulunamadi():
    oturum = SahteOturum(Cevap("<html>bakım</html>", GIRIS_SAYFASI))
    assert giris_yap(oturum, "u", "s") is GirisSonucu.FORM_BULUNAMADI
    assert oturum.postlar() == []


def test_post_zaman_asimi_cevap_yok():
    oturum = SahteOturum(Cevap(GIRIS_HTML, GIRIS_SAYFASI), requests.Timeout())
    assert giris_yap(oturum, "u", "s") is GirisSonucu.CEVAP_YOK


def test_hata_adresine_yonlendirme_hatali_sifre():
    oturum = SahteOturum(
        Cevap(GIRIS_HTML, GIRIS_SAYFASI),
        Cevap("", GIRIS_ADRESI, 302, {"Location": "/login.html?login_error=1"}),
    )
    assert giris_yap(oturum, "u", "s") is GirisSonucu.HATALI_SIFRE


def test_giris_sonrasi_baska_alan_adina_yonlendirme_izlenmez():
    oturum = SahteOturum(
        Cevap(GIRIS_HTML, GIRIS_SAYFASI),
        Cevap("", GIRIS_ADRESI, 302, {"Location": "https://kotu.com/"}),
    )
    assert giris_yap(oturum, "u", "s") is GirisSonucu.GSB_DEGIL
    assert len(oturum.cagrilar) == 2  # kotu.com'a gidilmedi


def test_baska_cihaz_sonucu():
    oturum = SahteOturum(
        Cevap(GIRIS_HTML, GIRIS_SAYFASI),
        Cevap("", GIRIS_ADRESI, 302, {"Location": "/maksimumCihazHakkiDolu.html"}),
        Cevap(BASKA_CIHAZ_HTML, KOK + "maksimumCihazHakkiDolu.html"),
    )
    assert giris_yap(oturum, "u", "s") is GirisSonucu.BASKA_CIHAZ
