"""Pencerede ve saat yanındaki simgede gösterilenler: renkler, kota metinleri, simge resmi.

Tkinter'a bağlı değil; pencere açmadan test edilebilir.
"""
from __future__ import annotations

from PIL import Image, ImageDraw

from .baglayici import BAGLANIYOR, BAGLI
from .portal import Kota

YESIL = "#2e9e5b"
SARI = "#d9a520"
KIRMIZI = "#d0453a"
CIZGI = "—"


def durum_rengi(durum: str) -> str:
    """Yeşil: bağlı, sarı: bağlanıyor, kırmızı: geri kalan her şey."""
    if durum == BAGLI:
        return YESIL
    if durum == BAGLANIYOR:
        return SARI
    return KIRMIZI


def _gb(deger: float | None) -> str:
    return CIZGI if deger is None else f"{deger:.2f}".replace(".", ",") + " GB"


def kota_satirlari(kota: Kota | None) -> list[tuple[str, str]]:
    """Kota kartındaki (başlık, değer) satırları. Bilinmeyen değer '—' olur."""
    kota = kota or Kota()
    gun = CIZGI if kota.kalan_gun is None else f"{kota.kalan_gun} gün"
    return [
        ("Genel kota", _gb(kota.genel_kalan_gb)),
        ("Sosyal medya", _gb(kota.sosyal_kalan_gb)),
        ("Kalan gün", gun),
    ]


def hesap_maskesi(kullanici: str) -> str:
    """'12345678901' -> '123******01'. Kısa adlar tamamen yıldızlanır."""
    if len(kullanici) < 6:
        return "*" * len(kullanici)
    return kullanici[:3] + "*" * (len(kullanici) - 5) + kullanici[-2:]


def simge_resmi(renk: str, boyut: int = 64) -> Image.Image:
    """Saat yanındaki simge: renkli daire içinde beyaz Wi-Fi yayları."""
    resim = Image.new("RGBA", (boyut, boyut), (0, 0, 0, 0))
    ciz = ImageDraw.Draw(resim)
    ciz.ellipse((1, 1, boyut - 2, boyut - 2), fill=renk)
    merkez_x, alt = boyut / 2, boyut * 0.72
    kalinlik = max(2, boyut // 14)
    for oran in (0.18, 0.32, 0.46):  # içten dışa üç yay
        r = boyut * oran
        ciz.arc((merkez_x - r, alt - r, merkez_x + r, alt + r), 225, 315, fill="white", width=kalinlik)
    nokta = max(2, boyut // 16)
    ciz.ellipse((merkez_x - nokta, alt - nokta, merkez_x + nokta, alt + nokta), fill="white")
    return resim
