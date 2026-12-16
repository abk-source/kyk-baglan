import sys
import types

import pytest

from kyk_baglan import ayarlar as ay


@pytest.fixture
def sahte_keyring(monkeypatch):
    """Gerçek Windows kasası yerine bellekte çalışan sahte keyring."""
    depo = {}
    mod = types.ModuleType("keyring")
    mod.set_password = lambda servis, kullanici, sifre: depo.__setitem__((servis, kullanici), sifre)
    mod.get_password = lambda servis, kullanici: depo.get((servis, kullanici))
    monkeypatch.setitem(sys.modules, "keyring", mod)
    return depo


def test_kaydet_yukle_ayni(tmp_path):
    a = ay.Ayarlar(kullanici_adi="12345678901", acilista_baslat=True)
    ay.ayarlari_kaydet(a, tmp_path)
    assert ay.ayarlari_yukle(tmp_path) == a


def test_dosya_yoksa_varsayilan(tmp_path):
    assert ay.ayarlari_yukle(tmp_path / "yok") == ay.Ayarlar()


def test_bozuk_json_varsayilan(tmp_path):
    (tmp_path / "ayarlar.json").write_text("{bozuk", encoding="utf-8")
    assert ay.ayarlari_yukle(tmp_path) == ay.Ayarlar()


def test_json_da_sifre_yok(tmp_path, sahte_keyring):
    ay.sifre_kaydet("ali", "GizliSifre123")
    ay.ayarlari_kaydet(ay.Ayarlar(kullanici_adi="ali"), tmp_path)
    metin = (tmp_path / "ayarlar.json").read_text(encoding="utf-8")
    assert "GizliSifre123" not in metin


def test_sifre_keyring(sahte_keyring):
    ay.sifre_kaydet("ali", "s1")
    assert sahte_keyring[("KYKBaglan", "ali")] == "s1"
    assert ay.sifre_oku("ali") == "s1"
    assert ay.sifre_oku("baskasi") is None
