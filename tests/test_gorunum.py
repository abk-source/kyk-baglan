"""Pencerede gösterilen metin ve renklerin testleri (pencere açılmadan)."""
from kyk_baglan.baglayici import BAGLANIYOR, BAGLI, CEVAP_YOK, HATALI_SIFRE
from kyk_baglan.gorunum import KIRMIZI, SARI, YESIL, durum_rengi, hesap_maskesi, kota_satirlari, simge_resmi
from kyk_baglan.portal import Kota


def test_durum_renkleri():
    assert durum_rengi(BAGLI) == YESIL
    assert durum_rengi(BAGLANIYOR) == SARI
    assert durum_rengi(CEVAP_YOK) == KIRMIZI
    assert durum_rengi(HATALI_SIFRE) == KIRMIZI


def test_kota_turkce_ondalikla_yazilir():
    satirlar = kota_satirlari(Kota(genel_kalan_gb=20.954, sosyal_kalan_gb=3.0, kalan_gun=12))
    assert satirlar == [("Genel kota", "20,95 GB"), ("Sosyal medya", "3,00 GB"), ("Kalan gün", "12 gün")]


def test_bilinmeyen_kota_cizgi_gosterir():
    assert [d for _, d in kota_satirlari(None)] == ["—", "—", "—"]
    assert [d for _, d in kota_satirlari(Kota(kalan_gun=5))] == ["—", "—", "5 gün"]


def test_hesap_ekranda_maskelenir():
    # Pencerenin ekran görüntüsü paylaşılırsa TC görünmesin
    assert hesap_maskesi("12345678901") == "123******01"
    assert hesap_maskesi("ali") == "***"
    assert hesap_maskesi("") == ""


def test_simge_resmi_kare_ve_saydam():
    resim = simge_resmi(YESIL, boyut=32)
    assert resim.size == (32, 32)
    assert resim.mode == "RGBA"
    assert resim.getpixel((0, 0))[3] == 0  # köşe saydam
