"""Radar: çevredeki GSBWIFI yayıncılarını (erişim noktalarını) sinyal ve banda göre gösterir.

Neden: Yurtta aynı adla (GSBWIFI) yayın yapan birçok cihaz var. Windows bazen uzaktaki,
zayıf ya da yavaş 2,4 GHz bandındaki birine takılı kalır. Radar hangisinin daha iyi
olduğunu gösterir. Hiçbir ayarı değiştirmez, kendiliğinden bağlantı da değiştirmez.

Tarama yalnız kullanıcı "Radar"a bastığında yapılır (Windows'un Wi-Fi API'si, wlanapi.dll).
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

GUCLU_FARK = 15        # bundan küçük puan farkı için "değiştir" denmez
BES_GHZ_BONUSU = 15    # 5/6 GHz genelde daha hızlı ve daha az kalabalıktır
BES_GHZ_ESIGI = 40     # ama sinyal bundan zayıfsa bonus verilmez
ZAYIF_SINYAL = 35
TARAMA_SURESI = 4.0    # Windows taramayı en geç ~4 saniyede bitirir


@dataclass(frozen=True)
class Yayinci:
    bssid: str
    sinyal: int        # Windows'un bağlantı kalitesi, 0-100
    rssi: int          # dBm
    frekans_mhz: int
    bagli: bool = False

    @property
    def bant(self) -> str:
        if self.frekans_mhz < 3000:
            return "2,4 GHz"
        if self.frekans_mhz < 5925:
            return "5 GHz"
        return "6 GHz"


@dataclass
class RadarSonucu:
    yayincilar: list[Yayinci] = field(default_factory=list)
    hata: str | None = None


def gsb_mi(ssid: str) -> bool:
    return re.sub(r"[^A-Z0-9]", "", ssid.upper()).startswith("GSB")


def bssid_metni(ham: bytes) -> str:
    return ":".join(f"{b:02x}" for b in ham)


def _puan(y: Yayinci) -> int:
    bonus = BES_GHZ_BONUSU if y.bant != "2,4 GHz" and y.sinyal >= BES_GHZ_ESIGI else 0
    return y.sinyal + bonus


def sirala(yayincilar: list[Yayinci]) -> list[Yayinci]:
    return sorted(yayincilar, key=_puan, reverse=True)


def _tanim(y: Yayinci) -> str:
    return f"{y.bant}, %{y.sinyal}"


def oneri(yayincilar: list[Yayinci]) -> str:
    if not yayincilar:
        return "Yakında GSBWIFI yayıncısı bulunamadı."
    en_iyi = sirala(yayincilar)[0]
    bagli = next((y for y in yayincilar if y.bagli), None)
    if en_iyi.sinyal < ZAYIF_SINYAL:
        return ("Buradaki bütün yayıncıların sinyali zayıf. Koridora ya da kapıya yakın bir yere "
                "geçmek en çok işe yarar.")
    if bagli is None:
        return (f"GSBWIFI'ye bağlı değilsiniz. En iyi yayıncı: {_tanim(en_iyi)}. "
                "GSBWIFI'ye bağlanınca Windows genellikle en güçlüsünü seçer.")
    if en_iyi is bagli or _puan(en_iyi) - _puan(bagli) < GUCLU_FARK:
        return f"Zaten en iyi yayıncılardan birine bağlısınız ({_tanim(bagli)})."
    return (f"Daha iyi bir yayıncı var ({_tanim(en_iyi)}; sizinki {_tanim(bagli)}). "
            "Wi-Fi'yi kapatıp açın: Windows yeniden bağlanırken genellikle en güçlüsünü seçer.")


# --- Windows Wi-Fi API'si (wlanapi.dll) -------------------------------------------
_ERISIM_REDDEDILDI = 5
_HIZMET_KAPALI = 1062


def _yapilar():
    import ctypes
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        _fields_ = [("a", ctypes.c_ulong), ("b", ctypes.c_ushort), ("c", ctypes.c_ushort),
                    ("d", ctypes.c_ubyte * 8)]

    class ARAYUZ(ctypes.Structure):  # WLAN_INTERFACE_INFO
        _fields_ = [("guid", GUID), ("ad", ctypes.c_wchar * 256), ("durum", wintypes.DWORD)]

    class ARAYUZ_LISTESI(ctypes.Structure):
        _fields_ = [("sayi", wintypes.DWORD), ("sira", wintypes.DWORD), ("ogeler", ARAYUZ * 1)]

    class SSID(ctypes.Structure):  # DOT11_SSID
        _fields_ = [("uzunluk", ctypes.c_ulong), ("ad", ctypes.c_ubyte * 32)]

    class HIZLAR(ctypes.Structure):  # WLAN_RATE_SET
        _fields_ = [("uzunluk", ctypes.c_ulong), ("hizlar", ctypes.c_ushort * 126)]

    class BSS(ctypes.Structure):  # WLAN_BSS_ENTRY
        _fields_ = [
            ("ssid", SSID), ("phy_id", ctypes.c_ulong), ("bssid", ctypes.c_ubyte * 6),
            ("bss_turu", ctypes.c_int), ("phy_turu", ctypes.c_int), ("rssi", ctypes.c_long),
            ("kalite", ctypes.c_ulong), ("bolgede", ctypes.c_ubyte), ("beacon", ctypes.c_ushort),
            ("zaman", ctypes.c_ulonglong), ("host_zaman", ctypes.c_ulonglong),
            ("yetenek", ctypes.c_ushort), ("frekans_khz", ctypes.c_ulong), ("hiz_kumesi", HIZLAR),
            ("ie_ofset", ctypes.c_ulong), ("ie_boyut", ctypes.c_ulong),
        ]

    class BSS_LISTESI(ctypes.Structure):
        _fields_ = [("toplam", wintypes.DWORD), ("sayi", wintypes.DWORD), ("ogeler", BSS * 1)]

    class BAGLANTI(ctypes.Structure):  # WLAN_CONNECTION_ATTRIBUTES (yalnız baştaki alanlar)
        _fields_ = [
            ("durum", wintypes.DWORD), ("mod", ctypes.c_int), ("profil", ctypes.c_wchar * 256),
            ("ssid", SSID), ("bss_turu", ctypes.c_int), ("bssid", ctypes.c_ubyte * 6),
            ("phy_turu", ctypes.c_int), ("phy_sira", ctypes.c_ulong), ("kalite", ctypes.c_ulong),
        ]

    return ctypes, wintypes, ARAYUZ, ARAYUZ_LISTESI, BSS, BSS_LISTESI, BAGLANTI


def tara(bekle: float = TARAMA_SURESI) -> RadarSonucu:
    """Wi-Fi kartlarını tarar, GSB adlı ağların yayıncılarını sıralı döndürür."""
    try:
        ctypes, wintypes, ARAYUZ, ARAYUZ_LISTESI, BSS, BSS_LISTESI, BAGLANTI = _yapilar()
        wlan = ctypes.WinDLL("wlanapi")
    except (ImportError, AttributeError, OSError):
        return RadarSonucu(hata="Radar yalnız Windows'ta çalışır.")

    surum, tutamac = wintypes.DWORD(), wintypes.HANDLE()
    kod = wlan.WlanOpenHandle(2, None, ctypes.byref(surum), ctypes.byref(tutamac))
    if kod != 0:
        return RadarSonucu(hata="Windows'un Wi-Fi hizmeti çalışmıyor.")
    try:
        liste = ctypes.POINTER(ARAYUZ_LISTESI)()
        if wlan.WlanEnumInterfaces(tutamac, None, ctypes.byref(liste)) != 0 or not liste.contents.sayi:
            return RadarSonucu(hata="Wi-Fi kartı bulunamadı.")
        try:
            n = liste.contents.sayi
            kartlar = list(ctypes.cast(ctypes.byref(liste.contents.ogeler), ctypes.POINTER(ARAYUZ * n)).contents)
            for kart in kartlar:
                wlan.WlanScan(tutamac, ctypes.byref(kart.guid), None, None, None)
            time.sleep(bekle)

            sonuc: list[Yayinci] = []
            for kart in kartlar:
                bagli_bssid = _bagli_bssid(ctypes, wintypes, wlan, tutamac, kart, BAGLANTI)
                bl = ctypes.POINTER(BSS_LISTESI)()
                kod = wlan.WlanGetNetworkBssList(tutamac, ctypes.byref(kart.guid), None, 3, False,
                                                 None, ctypes.byref(bl))
                if kod == _ERISIM_REDDEDILDI:
                    return RadarSonucu(hata=(
                        "Windows, Wi-Fi taraması için konum izni istiyor: Ayarlar → Gizlilik ve "
                        "güvenlik → Konum → \"Masaüstü uygulamalarının konumunuza erişmesine izin "
                        "verin\"i açın."))
                if kod != 0:
                    continue
                try:
                    m = bl.contents.sayi
                    if not m:
                        continue
                    for b in ctypes.cast(ctypes.byref(bl.contents.ogeler), ctypes.POINTER(BSS * m)).contents:
                        ad = bytes(b.ssid.ad[: b.ssid.uzunluk]).decode("utf-8", "replace")
                        if not gsb_mi(ad):
                            continue
                        bssid = bssid_metni(bytes(b.bssid))
                        sonuc.append(Yayinci(bssid, int(b.kalite), int(b.rssi),
                                             int(b.frekans_khz // 1000), bssid == bagli_bssid))
                finally:
                    wlan.WlanFreeMemory(bl)
            return RadarSonucu(sirala(sonuc))
        finally:
            wlan.WlanFreeMemory(liste)
    finally:
        wlan.WlanCloseHandle(tutamac, None)


def _bagli_bssid(ctypes, wintypes, wlan, tutamac, kart, BAGLANTI) -> str | None:
    """Kartın şu an bağlı olduğu yayıncı; bağlı değilse None."""
    boyut, veri, tur = wintypes.DWORD(), ctypes.c_void_p(), ctypes.c_int()
    kod = wlan.WlanQueryInterface(tutamac, ctypes.byref(kart.guid), 7, None,  # 7: current_connection
                                  ctypes.byref(boyut), ctypes.byref(veri), ctypes.byref(tur))
    if kod != 0 or not veri.value:
        return None
    try:
        baglanti = ctypes.cast(veri, ctypes.POINTER(BAGLANTI)).contents
        return bssid_metni(bytes(baglanti.bssid))
    finally:
        wlan.WlanFreeMemory(veri)
