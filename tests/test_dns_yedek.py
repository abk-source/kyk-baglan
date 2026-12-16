"""DNS yedeği: sistem DNS'i (ör. SplitWire, DNSCrypt) wifi.gsb.gov.tr'yi bulamazsa ağın kendi DNS'ine sorulur."""
import socket
import struct

import pytest

from kyk_baglan.dns_yedek import cevabi_coz, sorgu_paketi, sunuculari_ayikla, yedekli_getaddrinfo


def cevap_paketi(kimlik, ip, bayrak=0x8180):
    """Elle kurulmuş DNS cevabı: 1 soru, 1 A kaydı (ad alanı sıkıştırılmış işaretçiyle)."""
    soru = sorgu_paketi("wifi.gsb.gov.tr", kimlik)[12:]
    baslik = struct.pack(">HHHHHH", kimlik, bayrak, 1, 1, 0, 0)
    kayit = struct.pack(">HHHIH", 0xC00C, 1, 1, 60, 4) + socket.inet_aton(ip)
    return baslik + soru + kayit


def test_sorgu_paketi_bicimi():
    paket = sorgu_paketi("wifi.gsb.gov.tr", 0x1234)
    assert paket[:2] == b"\x12\x34"
    assert paket[12:] == b"\x04wifi\x03gsb\x03gov\x02tr\x00\x00\x01\x00\x01"


def test_cevabi_coz():
    assert cevabi_coz(cevap_paketi(7, "10.106.7.25"), 7) == "10.106.7.25"


def test_baska_kimlikli_cevap_reddedilir():
    assert cevabi_coz(cevap_paketi(7, "10.106.7.25"), 8) is None


def test_hata_kodlu_cevap_none():
    assert cevabi_coz(cevap_paketi(7, "10.106.7.25", bayrak=0x8183), 7) is None  # NXDOMAIN


def test_bozuk_paket_none():
    assert cevabi_coz(b"\x00\x07\x81", 7) is None


def test_sunuculari_ayikla_yerel_ve_bozuklari_atar():
    degerler = ["10.106.4.20", "127.0.0.1", "192.168.8.1 8.8.8.8", "", "::1", "10.106.4.20", "abc"]
    assert sunuculari_ayikla(degerler) == ["10.106.4.20", "192.168.8.1", "8.8.8.8"]


class Ortam:
    def __init__(self, sistem_bulur=False):
        self.sistem_bulur = sistem_bulur
        self.asil_cagrilar = []
        self.sorular = []

    def asil(self, host, port, *a, **k):
        self.asil_cagrilar.append(host)
        if self.sistem_bulur or host[0].isdigit():
            return [("sonuc", host, port)]
        raise socket.gaierror(11001, "DNS adı yok")

    def sor(self, ad, sunucu):
        self.sorular.append((ad, sunucu))
        return "10.106.7.25" if sunucu == "10.106.4.20" else None

    def kur(self, sunucular=("192.168.1.1", "10.106.4.20")):
        return yedekli_getaddrinfo(self.asil, lambda: list(sunucular), self.sor)


def test_sistem_bulursa_yedege_gidilmez():
    o = Ortam(sistem_bulur=True)
    assert o.kur()("wifi.gsb.gov.tr", 443) == [("sonuc", "wifi.gsb.gov.tr", 443)]
    assert o.sorular == []


def test_sistem_bulamazsa_ag_dnsine_sorulur():
    o = Ortam()
    assert o.kur()("wifi.gsb.gov.tr", 443) == [("sonuc", "10.106.7.25", 443)]
    assert o.sorular == [("wifi.gsb.gov.tr", "192.168.1.1"), ("wifi.gsb.gov.tr", "10.106.4.20")]


def test_yalniz_portal_adresi_icin_calisir():
    o = Ortam()
    with pytest.raises(socket.gaierror):
        o.kur()("www.example.com", 443)
    assert o.sorular == []


def test_hicbir_sunucu_bulamazsa_asil_hata_kalir():
    o = Ortam()
    with pytest.raises(socket.gaierror):
        o.kur(sunucular=("192.168.1.1",))("wifi.gsb.gov.tr", 443)
