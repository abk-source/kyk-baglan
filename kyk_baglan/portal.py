"""GSB portalı ile konuşan kısım.

ŞİMDİLİK yalnız ortak tipler burada. Giriş, kota okuma ve başka cihazı kapatma
fonksiyonları, yurtta kaydedilen gerçek portal sayfalarına göre (plan: Task 0, 3, 4)
yazılacak.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

PORTAL_ADRESI = "https://wifi.gsb.gov.tr"


class GirisSonucu(Enum):
    BASARILI = "basarili"
    HATALI_SIFRE = "hatali_sifre"
    BASKA_CIHAZ = "baska_cihaz"
    CEVAP_YOK = "cevap_yok"
    FORM_BULUNAMADI = "form_bulunamadi"
    GSB_DEGIL = "gsb_degil"


@dataclass
class Kota:
    genel_kalan_gb: float | None = None
    sosyal_kalan_gb: float | None = None
    kalan_gun: int | None = None
