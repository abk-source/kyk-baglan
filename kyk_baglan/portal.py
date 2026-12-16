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


# --- YER TUTUCULAR: Task 3-4'te gerçekleri yazılacak --------------------------
# Portala hiçbir istek atmazlar. Baglayici hatayı yakalar ve "Portal cevap vermiyor"
# gösterir; okulda/evde internet olduğu için bunlar hiç çağrılmaz.
class HenuzYazilmadi(NotImplementedError):
    pass


def giris_yap(oturum, kullanici: str, sifre: str) -> GirisSonucu:
    raise HenuzYazilmadi("Portal girişi keşiften (Task 0) sonra yazılacak.")


def kota_oku(oturum) -> Kota | None:
    raise HenuzYazilmadi("Kota okuma keşiften (Task 0) sonra yazılacak.")


def diger_oturumu_kapat(oturum) -> GirisSonucu:
    raise HenuzYazilmadi("Başka cihazı kapatma keşiften (Task 0) sonra yazılacak.")
