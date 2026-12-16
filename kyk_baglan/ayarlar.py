"""Ayarlar ve şifre saklama.

Kullanıcı adı ve basit ayarlar %APPDATA%\\KYKBaglan\\ayarlar.json dosyasında durur.
Şifre bu dosyaya ASLA yazılmaz; Windows Kimlik Bilgisi Yöneticisi'nde (keyring) saklanır.
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path

SERVIS_ADI = "KYKBaglan"
DOSYA_ADI = "ayarlar.json"


@dataclass
class Ayarlar:
    kullanici_adi: str = ""
    acilista_baslat: bool = False


def varsayilan_klasor() -> Path:
    """Windows'ta %APPDATA%\\KYKBaglan, başka sistemlerde ~/.kykbaglan."""
    appdata = os.environ.get("APPDATA")
    return Path(appdata) / "KYKBaglan" if appdata else Path.home() / ".kykbaglan"


def ayarlari_yukle(klasor: Path) -> Ayarlar:
    """Dosya yoksa ya da bozuksa varsayılan ayarları döner, hata fırlatmaz."""
    try:
        veri = json.loads((Path(klasor) / DOSYA_ADI).read_text(encoding="utf-8"))
        bilinen = {f.name for f in fields(Ayarlar)}
        return Ayarlar(**{k: v for k, v in veri.items() if k in bilinen})
    except (OSError, ValueError, TypeError, AttributeError):
        return Ayarlar()


def ayarlari_kaydet(ayarlar: Ayarlar, klasor: Path) -> None:
    klasor = Path(klasor)
    klasor.mkdir(parents=True, exist_ok=True)
    (klasor / DOSYA_ADI).write_text(
        json.dumps(asdict(ayarlar), ensure_ascii=False, indent=2), encoding="utf-8"
    )


def sifre_kaydet(kullanici: str, sifre: str) -> None:
    import keyring  # Windows'ta Kimlik Bilgisi Yöneticisi'ni kullanır

    keyring.set_password(SERVIS_ADI, kullanici, sifre)


def sifre_oku(kullanici: str) -> str | None:
    import keyring

    return keyring.get_password(SERVIS_ADI, kullanici)
