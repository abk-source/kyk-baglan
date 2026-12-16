"""Radar: çevredeki GSBWIFI yayıncılarını sıralama ve öneri metni (Windows'a dokunmadan)."""
import pytest

from kyk_baglan.radar import Yayinci, bssid_baytlari, bssid_metni, gsb_mi, gsb_profili, oneri, sirala


def y(sinyal, mhz=2462, bagli=False, son="aa"):
    return Yayinci(bssid=f"00:11:22:33:44:{son}", sinyal=sinyal, rssi=-90 + sinyal // 2, frekans_mhz=mhz, bagli=bagli)


def test_bant():
    assert y(50, 2412).bant == "2,4 GHz"
    assert y(50, 5220).bant == "5 GHz"
    assert y(50, 6115).bant == "6 GHz"


def test_gsb_ag_adi():
    assert gsb_mi("GSBWIFI")
    assert gsb_mi("GSB WiFi")
    assert gsb_mi("gsb_wifi_2")
    assert not gsb_mi("HUAWEI_B535_274C")
    assert not gsb_mi("")


def test_bssid_metni():
    assert bssid_metni(bytes([0, 0x11, 0x22, 0x33, 0xC1, 0xF0])) == "00:11:22:33:c1:f0"


def test_bssid_baytlari_geri_cevirir():
    assert bssid_baytlari("00:11:22:33:c1:f0") == bytes([0, 0x11, 0x22, 0x33, 0xC1, 0xF0])
    with pytest.raises(ValueError):
        bssid_baytlari("00:11:22")


def test_gsb_profili_once_bagli_olani_secer():
    assert gsb_profili(["Ev", "GSB WiFi", "GSBWIFI"], bagli_profil="GSBWIFI") == "GSBWIFI"


def test_gsb_profili_kayitlilardan_secer():
    assert gsb_profili(["Ev", "GSBWIFI"], bagli_profil="Ev") == "GSBWIFI"


def test_gsb_profili_yoksa_none():
    assert gsb_profili(["Ev", "HUAWEI_B535_274C"], bagli_profil=None) is None


def test_yeterli_sinyalde_5ghz_one_gecer():
    iki = y(60, 2462, son="01")
    bes = y(52, 5220, son="02")
    assert sirala([iki, bes]) == [bes, iki]


def test_zayif_5ghz_one_gecmez():
    iki = y(55, 2462, son="01")
    bes = y(30, 5220, son="02")
    assert sirala([bes, iki]) == [iki, bes]


def test_oneri_yayinci_yok():
    assert "bulunamadı" in oneri([])


def test_oneri_zaten_en_iyisi():
    assert "en iyi" in oneri([y(63, 5220, bagli=True, son="01"), y(50, 2462, son="02")])


def test_oneri_kucuk_fark_icin_degistirme_demez():
    metin = oneri([y(60, 2462, bagli=True, son="01"), y(66, 2462, son="02")])
    assert "en iyi" in metin


def test_oneri_daha_iyisi_var():
    metin = oneri([y(45, 2462, bagli=True, son="01"), y(63, 5220, son="02")])
    assert "Daha iyi" in metin and "5 GHz" in metin and "%63" in metin and "%45" in metin


def test_oneri_gsbye_bagli_degil():
    metin = oneri([y(63, 5220, son="01")])
    assert "bağlı değilsiniz" in metin and "%63" in metin


def test_oneri_her_yer_zayif():
    metin = oneri([y(20, 2462, bagli=True, son="01"), y(25, 2462, son="02")])
    assert "zayıf" in metin
