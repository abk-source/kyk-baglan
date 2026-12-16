from unittest import mock

import requests

from kyk_baglan.internet import AgDurumu, KONTROL_ADRESI, internet_kontrol


def _oturum(govde="", url=KONTROL_ADRESI, hata=None):
    oturum = mock.Mock(spec=requests.Session)
    if hata:
        oturum.get.side_effect = hata
    else:
        cevap = mock.Mock()
        cevap.text = govde
        cevap.url = url
        oturum.get.return_value = cevap
    return oturum


def test_internet_var():
    assert internet_kontrol(_oturum("Microsoft Connect Test")) == (AgDurumu.ONLINE, None)


def test_gsb_portalina_yonlendirme():
    url = "https://wifi.gsb.gov.tr/login.html"
    assert internet_kontrol(_oturum("<html>giris</html>", url)) == (AgDurumu.PORTAL, url)


def test_baska_alan_adina_yonlendirme_de_portal():
    url = "http://kafe-wifi.example/login"
    assert internet_kontrol(_oturum("<html>", url)) == (AgDurumu.PORTAL, url)


def test_baglanti_hatasi_yok():
    assert internet_kontrol(_oturum(hata=requests.ConnectionError())) == (AgDurumu.YOK, None)


def test_zaman_asimi_yok():
    assert internet_kontrol(_oturum(hata=requests.Timeout())) == (AgDurumu.YOK, None)


def test_timeout_ve_yonlendirme_parametreleri():
    o = _oturum("Microsoft Connect Test")
    internet_kontrol(o)
    _, kwargs = o.get.call_args
    assert kwargs["timeout"] == 10 and kwargs["allow_redirects"] is True
