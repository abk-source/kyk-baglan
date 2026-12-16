import threading

import pytest

from kyk_baglan.baglayici import Baglayici
from kyk_baglan.internet import AgDurumu
from kyk_baglan.portal import GirisSonucu, Kota

GSB_URL = "https://wifi.gsb.gov.tr/login.html"


class Sahne:
    """Portal ve interneti taklit eden sahte ortam."""

    def __init__(self):
        self.ag = (AgDurumu.PORTAL, GSB_URL)
        self.giris_sonuclari = []
        self.giris_cagrilari = 0
        self.kapat_cagrilari = 0
        self.kapat_sonucu = GirisSonucu.BASARILI
        self.cihaz_cevabi = False
        self.bildirimler = []
        self.kota = Kota(20.95, 4.2, 15)
        self.kota_cagrilari = 0
        self.zaman = 1000.0  # sahte saat (saniye)

    def baglayici(self, sifre="s"):
        return Baglayici(
            "ali",
            sifre_getir=lambda: sifre,
            bildir=lambda m, k: self.bildirimler.append((m, k)),
            baska_cihaz_sor=lambda: self.cihaz_cevabi,
            internet_kontrol=lambda o: self.ag,
            giris_yap=self._giris,
            kota_oku=self._kota,
            diger_oturumu_kapat=self._kapat,
            oturum=object(),
            saat=lambda: self.zaman,
        )

    def _kota(self, oturum):
        self.kota_cagrilari += 1
        return self.kota

    def _giris(self, oturum, kullanici, sifre):
        self.giris_cagrilari += 1
        return self.giris_sonuclari.pop(0) if self.giris_sonuclari else GirisSonucu.CEVAP_YOK

    def _kapat(self, oturum):
        self.kapat_cagrilari += 1
        return self.kapat_sonucu

    @property
    def son_mesaj(self):
        return self.bildirimler[-1][0]


@pytest.fixture
def s():
    return Sahne()


def test_online_iken_30_bekler_ve_giris_yapmaz(s):
    s.ag = (AgDurumu.ONLINE, None)
    b = s.baglayici()
    assert b.tur() == 30
    assert s.giris_cagrilari == 0
    assert s.son_mesaj == "Bağlı"


def test_cevap_yoksa_bekleme_artar(s):
    b = s.baglayici()
    assert [b.tur() for _ in range(5)] == [15, 30, 60, 120, 120]
    assert s.son_mesaj == "Portal cevap vermiyor"


def test_basaridan_sonra_bekleme_sifirlanir(s):
    b = s.baglayici()
    b.tur(); b.tur()
    s.giris_sonuclari = [GirisSonucu.BASARILI]
    assert b.tur() == 30
    assert s.bildirimler[-1] == ("Bağlı", s.kota)
    assert b.tur() == 15  # yeni kopmada baştan başlar


def test_hatali_sifrede_durur_ta_ki_simdi_baglan(s):
    s.giris_sonuclari = [GirisSonucu.HATALI_SIFRE]
    b = s.baglayici()
    b.tur()
    assert s.son_mesaj == "Hatalı şifre"
    b.tur(); b.tur()
    assert s.giris_cagrilari == 1
    b.simdi_baglan()
    b.tur()
    assert s.giris_cagrilari == 2


def test_baska_cihaz_hayir_ise_kapatmaz(s):
    s.giris_sonuclari = [GirisSonucu.BASKA_CIHAZ]
    b = s.baglayici()
    b.tur()
    assert s.kapat_cagrilari == 0
    assert s.son_mesaj == "Başka cihaz bağlı"
    b.tur()
    assert s.giris_cagrilari == 1  # her 15 sn'de tekrar sormaz


def test_baska_cihaz_evet_ise_kapatir(s):
    s.giris_sonuclari = [GirisSonucu.BASKA_CIHAZ]
    s.cihaz_cevabi = True
    b = s.baglayici()
    assert b.tur() == 30
    assert s.kapat_cagrilari == 1
    assert s.son_mesaj == "Bağlı"


def test_gsb_disi_portala_sifre_gondermez(s):
    s.ag = (AgDurumu.PORTAL, "http://kafe-wifi.example/login")
    b = s.baglayici()
    b.tur()
    assert s.giris_cagrilari == 0
    assert s.son_mesaj == "Bu ağ GSB değil"


def test_internet_yok(s):
    s.ag = (AgDurumu.YOK, None)
    b = s.baglayici()
    assert b.tur() == 30
    assert s.giris_cagrilari == 0
    assert s.son_mesaj == "İnternet yok"


def test_sifre_yoksa_giris_yapmaz(s):
    b = s.baglayici(sifre=None)
    b.tur()
    assert s.giris_cagrilari == 0
    assert s.son_mesaj == "Hesap bilgisi eksik"


def test_ayni_anda_iki_tur_calismaz(s):
    b = s.baglayici()
    b._kilit.acquire()
    try:
        assert b.tur() == 30
        assert s.giris_cagrilari == 0
    finally:
        b._kilit.release()


def test_calistir_durdurulunca_biter(s):
    s.ag = (AgDurumu.ONLINE, None)
    b = s.baglayici()
    t = threading.Thread(target=b.calistir)
    t.start()
    b.durdur()
    t.join(timeout=2)
    assert not t.is_alive()


def test_beklenmedik_hata_donguyu_oldurmez(s):
    b = s.baglayici()
    def patla(o, k, p):
        raise RuntimeError("beklenmedik")
    b._giris_yap = patla
    assert b.tur() == 15
    assert s.son_mesaj == "Portal cevap vermiyor"


def test_bagliyken_kota_okunur_ve_5_dakikada_bir_yenilenir(s):
    s.ag = (AgDurumu.ONLINE, None)
    b = s.baglayici()
    b.tur()
    assert s.kota_cagrilari == 1
    assert s.bildirimler[-1] == ("Bağlı", s.kota)

    s.zaman += 299
    b.tur()
    assert s.kota_cagrilari == 1  # 5 dakika dolmadı, portala gidilmez
    assert s.bildirimler[-1] == ("Bağlı", s.kota)

    s.zaman += 1
    b.tur()
    assert s.kota_cagrilari == 2


def test_kota_okunamazsa_eskisi_gosterilir(s):
    # Ör. portal o an cevap vermedi ya da ev ağındayız: elde ne varsa o kalır
    s.ag = (AgDurumu.ONLINE, None)
    b = s.baglayici()
    b.tur()
    eski = s.kota
    s.kota = None
    s.zaman += 300
    b.tur()
    assert s.bildirimler[-1] == ("Bağlı", eski)


def test_girisin_hemen_ardindan_kota_tekrar_okunmaz(s):
    s.giris_sonuclari = [GirisSonucu.BASARILI]
    b = s.baglayici()
    b.tur()
    assert s.kota_cagrilari == 1
    s.ag = (AgDurumu.ONLINE, None)
    s.zaman += 30
    b.tur()
    assert s.kota_cagrilari == 1


def test_bagliyken_kota_hatasi_donguyu_oldurmez(s):
    s.ag = (AgDurumu.ONLINE, None)
    b = s.baglayici()
    def patla(o):
        raise RuntimeError("kota yok")
    b._kota_oku = patla
    assert b.tur() == 30
    assert s.bildirimler[-1] == ("Bağlı", None)


def test_kota_okunamazsa_yine_bagli(s):
    s.giris_sonuclari = [GirisSonucu.BASARILI]
    b = s.baglayici()
    def patla(o):
        raise RuntimeError("kota yok")
    b._kota_oku = patla
    assert b.tur() == 30
    assert s.bildirimler[-1] == ("Bağlı", None)
