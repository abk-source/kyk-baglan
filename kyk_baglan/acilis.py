"""Windows açılışında programı başlatma.

Yalnız o anki kullanıcının kayıt defteri kısmına (HKEY_CURRENT_USER) yazar;
yönetici izni gerekmez, başka kullanıcıları etkilemez.
"""
from __future__ import annotations

import sys
from pathlib import Path

ANAHTAR = r"Software\Microsoft\Windows\CurrentVersion\Run"
DEGER_ADI = "KYKBaglan"


def acilista_baslat(etkin: bool, exe_yolu: str, reg=None) -> None:
    """etkin=True: açılışta `exe_yolu` çalışır. False: kayıt silinir (yoksa sessizce geçer)."""
    if reg is None:
        import winreg as reg  # yalnız Windows'ta var; testler sahtesini verir

    with reg.OpenKey(reg.HKEY_CURRENT_USER, ANAHTAR, 0, reg.KEY_SET_VALUE) as anahtar:
        if etkin:
            # Tırnak: yolda boşluk varsa ("Program Files") Windows yanlış bölmesin
            reg.SetValueEx(anahtar, DEGER_ADI, 0, reg.REG_SZ, f'"{exe_yolu}"')
        else:
            try:
                reg.DeleteValue(anahtar, DEGER_ADI)
            except FileNotFoundError:
                pass


def calisan_program_yolu() -> str:
    """.exe olarak çalışıyorsa exe'nin yolu; geliştirme sırasında boş metin (kayıt yapılmaz)."""
    if getattr(sys, "frozen", False):  # PyInstaller ile paketlenmiş
        return str(Path(sys.executable).resolve())
    return ""
