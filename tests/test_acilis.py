"""Açılışta başlatma: kayıt defterine (registry) doğru değer yazılıyor/siliniyor mu?

Gerçek kayıt defterine dokunmamak için `winreg` yerine sahte bir nesne (MagicMock) verilir.
"""
from unittest.mock import MagicMock

from kyk_baglan.acilis import ANAHTAR, DEGER_ADI, acilista_baslat


def sahte_kayit():
    reg = MagicMock()
    reg.OpenKey.return_value.__enter__.return_value = "anahtar"
    return reg


def test_etkin_degeri_yazar():
    reg = sahte_kayit()
    acilista_baslat(True, r"C:\Program Files\KYK Bağlan\KYKBaglan.exe", reg=reg)
    assert reg.OpenKey.call_args.args[1] == ANAHTAR
    reg.SetValueEx.assert_called_once_with(
        "anahtar", "KYKBaglan", 0, reg.REG_SZ, r'"C:\Program Files\KYK Bağlan\KYKBaglan.exe"'
    )
    reg.DeleteValue.assert_not_called()


def test_devre_disi_degeri_siler():
    reg = sahte_kayit()
    acilista_baslat(False, "x.exe", reg=reg)
    reg.DeleteValue.assert_called_once_with("anahtar", DEGER_ADI)
    reg.SetValueEx.assert_not_called()


def test_deger_yokken_silmek_hata_vermez():
    reg = sahte_kayit()
    reg.DeleteValue.side_effect = FileNotFoundError
    acilista_baslat(False, "x.exe", reg=reg)  # hata fırlatmamalı
