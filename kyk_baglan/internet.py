"""İnternet var mı, yoksa bir giriş sayfasının (portal) arkasında mıyız?

Windows'un kendi kullandığı test adresine istek atılır. Gövde tam olarak
"Microsoft Connect Test" ise internet vardır. Başka bir şey dönerse araya bir
portal girmiştir (KYK'da wifi.gsb.gov.tr).
"""
from __future__ import annotations

from enum import Enum

import requests

KONTROL_ADRESI = "http://www.msftconnecttest.com/connecttest.txt"
BEKLENEN_GOVDE = "Microsoft Connect Test"


class AgDurumu(Enum):
    ONLINE = "online"   # internet var
    PORTAL = "portal"   # bir giriş sayfasına yönlendiriliyoruz
    YOK = "yok"         # ağ yok / cevap gelmiyor


def internet_kontrol(oturum: requests.Session) -> tuple[AgDurumu, str | None]:
    """(durum, yönlendirilen_url) döner. Hiçbir ağ hatasını dışarı sızdırmaz."""
    try:
        cevap = oturum.get(KONTROL_ADRESI, timeout=10, allow_redirects=True)
    except requests.RequestException:
        return AgDurumu.YOK, None
    if cevap.text.strip() == BEKLENEN_GOVDE:
        return AgDurumu.ONLINE, None
    return AgDurumu.PORTAL, cevap.url
