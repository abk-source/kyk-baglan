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


def bssid_baytlari(metin: str) -> bytes:
    """'00:11:22:33:c1:f0' -> 6 bayt."""
    parcalar = metin.split(":")
    if len(parcalar) != 6:
        raise ValueError(f"geçersiz BSSID: {metin}")
    return bytes(int(p, 16) for p in parcalar)


def gsb_profili(profiller: list[str], bagli_profil: str | None) -> str | None:
    """Geçiş için kullanılacak kayıtlı Wi-Fi profili: önce şu an bağlı olan (GSB ise)."""
    if bagli_profil and gsb_mi(bagli_profil):
        return bagli_profil
    return next((p for p in profiller if gsb_mi(p)), None)


# --- Windows Wi-Fi API'si (wlanapi.dll) -------------------------------------------
_ERISIM_REDDEDILDI = 5
_KONUM_IZNI = ("Windows, Wi-Fi taraması için konum izni istiyor: Ayarlar → Gizlilik ve güvenlik → "
               "Konum → \"Masaüstü uygulamalarının konumunuza erişmesine izin verin\"i açın.")
_BOS_BSSID = "00:00:00:00:00:00"
GECIS_BEKLEME = 15.0   # en fazla bu kadar beklenir
YANLIS_YAYINCI = 4.0   # başka yayıncıya bu kadar süre bağlı kalırsa geçiş olmamış sayılır


class _WlanHatasi(Exception):
    pass


class _Wlan:
    """wlanapi.dll'i açar/kapatır; `with _Wlan() as w:` biçiminde kullanılır."""

    def __enter__(self):
        try:
            import ctypes
            from ctypes import wintypes
            self.ct, self.wt = ctypes, wintypes
            self.dll = ctypes.WinDLL("wlanapi")
        except (ImportError, AttributeError, OSError):
            raise _WlanHatasi("Radar yalnız Windows'ta çalışır.")
        self._yapilari_kur()
        surum, self.tutamac = self.wt.DWORD(), self.wt.HANDLE()
        if self.dll.WlanOpenHandle(2, None, self.ct.byref(surum), self.ct.byref(self.tutamac)) != 0:
            raise _WlanHatasi("Windows'un Wi-Fi hizmeti çalışmıyor.")
        liste = self.ct.POINTER(self.ARAYUZ_LISTESI)()
        kod = self.dll.WlanEnumInterfaces(self.tutamac, None, self.ct.byref(liste))
        if kod != 0 or not liste.contents.sayi:
            self.dll.WlanCloseHandle(self.tutamac, None)
            raise _WlanHatasi("Wi-Fi kartı bulunamadı.")
        n = liste.contents.sayi
        dizi = self.ct.cast(self.ct.byref(liste.contents.ogeler), self.ct.POINTER(self.ARAYUZ * n)).contents
        self.kartlar = [self.ARAYUZ.from_buffer_copy(k) for k in dizi]  # kopyala, sonra serbest bırak
        self.dll.WlanFreeMemory(liste)
        return self

    def __exit__(self, *_):
        self.dll.WlanCloseHandle(self.tutamac, None)

    def _yapilari_kur(self) -> None:
        ct, wt = self.ct, self.wt

        class GUID(ct.Structure):
            _fields_ = [("a", ct.c_ulong), ("b", ct.c_ushort), ("c", ct.c_ushort), ("d", ct.c_ubyte * 8)]

        class ARAYUZ(ct.Structure):  # WLAN_INTERFACE_INFO
            _fields_ = [("guid", GUID), ("ad", ct.c_wchar * 256), ("durum", wt.DWORD)]

        class ARAYUZ_LISTESI(ct.Structure):
            _fields_ = [("sayi", wt.DWORD), ("sira", wt.DWORD), ("ogeler", ARAYUZ * 1)]

        class SSID(ct.Structure):  # DOT11_SSID
            _fields_ = [("uzunluk", ct.c_ulong), ("ad", ct.c_ubyte * 32)]

        class HIZLAR(ct.Structure):  # WLAN_RATE_SET
            _fields_ = [("uzunluk", ct.c_ulong), ("hizlar", ct.c_ushort * 126)]

        class BSS(ct.Structure):  # WLAN_BSS_ENTRY
            _fields_ = [
                ("ssid", SSID), ("phy_id", ct.c_ulong), ("bssid", ct.c_ubyte * 6),
                ("bss_turu", ct.c_int), ("phy_turu", ct.c_int), ("rssi", ct.c_long),
                ("kalite", ct.c_ulong), ("bolgede", ct.c_ubyte), ("beacon", ct.c_ushort),
                ("zaman", ct.c_ulonglong), ("host_zaman", ct.c_ulonglong),
                ("yetenek", ct.c_ushort), ("frekans_khz", ct.c_ulong), ("hiz_kumesi", HIZLAR),
                ("ie_ofset", ct.c_ulong), ("ie_boyut", ct.c_ulong),
            ]

        class BSS_LISTESI(ct.Structure):
            _fields_ = [("toplam", wt.DWORD), ("sayi", wt.DWORD), ("ogeler", BSS * 1)]

        class BAGLANTI(ct.Structure):  # WLAN_CONNECTION_ATTRIBUTES (yalnız baştaki alanlar)
            _fields_ = [
                ("durum", wt.DWORD), ("mod", ct.c_int), ("profil", ct.c_wchar * 256),
                ("ssid", SSID), ("bss_turu", ct.c_int), ("bssid", ct.c_ubyte * 6),
                ("phy_turu", ct.c_int), ("phy_sira", ct.c_ulong), ("kalite", ct.c_ulong),
            ]

        class PROFIL(ct.Structure):  # WLAN_PROFILE_INFO
            _fields_ = [("ad", ct.c_wchar * 256), ("bayrak", wt.DWORD)]

        class PROFIL_LISTESI(ct.Structure):
            _fields_ = [("sayi", wt.DWORD), ("sira", wt.DWORD), ("ogeler", PROFIL * 1)]

        class BSSID_LISTESI(ct.Structure):  # DOT11_BSSID_LIST, tek BSSID'li
            _fields_ = [("tur", ct.c_ubyte), ("revizyon", ct.c_ubyte), ("boyut", ct.c_ushort),
                        ("sayi", ct.c_ulong), ("toplam", ct.c_ulong), ("bssid", ct.c_ubyte * 6)]

        class BAGLANTI_PARAMETRELERI(ct.Structure):  # WLAN_CONNECTION_PARAMETERS
            _fields_ = [("mod", ct.c_int), ("profil", ct.c_wchar_p), ("ssid", ct.c_void_p),
                        ("bssid_listesi", ct.POINTER(BSSID_LISTESI)), ("bss_turu", ct.c_int),
                        ("bayrak", wt.DWORD)]

        for ad, yapi in locals().copy().items():
            if ad.isupper():
                setattr(self, ad, yapi)

    def bagli(self, kart) -> tuple[str, str] | None:
        """(profil adı, BSSID) — kart bir ağa bağlı değilse None."""
        ct = self.ct
        boyut, veri, tur = self.wt.DWORD(), ct.c_void_p(), ct.c_int()
        kod = self.dll.WlanQueryInterface(self.tutamac, ct.byref(kart.guid), 7, None,  # 7: current_connection
                                          ct.byref(boyut), ct.byref(veri), ct.byref(tur))
        if kod != 0 or not veri.value:
            return None
        try:
            b = ct.cast(veri, ct.POINTER(self.BAGLANTI)).contents
            return b.profil, bssid_metni(bytes(b.bssid))
        finally:
            self.dll.WlanFreeMemory(veri)

    def profiller(self, kart) -> list[str]:
        ct = self.ct
        liste = ct.POINTER(self.PROFIL_LISTESI)()
        if self.dll.WlanGetProfileList(self.tutamac, ct.byref(kart.guid), None, ct.byref(liste)) != 0:
            return []
        try:
            n = liste.contents.sayi
            if not n:
                return []
            dizi = ct.cast(ct.byref(liste.contents.ogeler), ct.POINTER(self.PROFIL * n)).contents
            return [p.ad for p in dizi]
        finally:
            self.dll.WlanFreeMemory(liste)

    def yayincilar(self, kart) -> list[Yayinci]:
        ct = self.ct
        bagli = self.bagli(kart)
        bl = ct.POINTER(self.BSS_LISTESI)()
        kod = self.dll.WlanGetNetworkBssList(self.tutamac, ct.byref(kart.guid), None, 3, False, None, ct.byref(bl))
        if kod == _ERISIM_REDDEDILDI:
            raise _WlanHatasi(_KONUM_IZNI)
        if kod != 0:
            return []
        try:
            m = bl.contents.sayi
            if not m:
                return []
            sonuc = []
            for b in ct.cast(ct.byref(bl.contents.ogeler), ct.POINTER(self.BSS * m)).contents:
                ad = bytes(b.ssid.ad[: b.ssid.uzunluk]).decode("utf-8", "replace")
                if gsb_mi(ad):
                    bssid = bssid_metni(bytes(b.bssid))
                    sonuc.append(Yayinci(bssid, int(b.kalite), int(b.rssi), int(b.frekans_khz // 1000),
                                         bagli is not None and bssid == bagli[1]))
            return sonuc
        finally:
            self.dll.WlanFreeMemory(bl)

    def baglan(self, kart, profil: str, bssid: str) -> int:
        ct = self.ct
        liste = self.BSSID_LISTESI(0x80, 1, ct.sizeof(self.BSSID_LISTESI), 1, 1,
                                   (ct.c_ubyte * 6)(*bssid_baytlari(bssid)))
        parametre = self.BAGLANTI_PARAMETRELERI(0, profil, None, ct.pointer(liste), 1, 0)  # profil modu, altyapı
        # Aynı ağa bağlıyken Windows yayıncı isteğini yok sayıyor; önce bağlantı kesilir.
        if self.bagli(kart):
            self.dll.WlanDisconnect(self.tutamac, ct.byref(kart.guid), None)
            time.sleep(1)
        return self.dll.WlanConnect(self.tutamac, ct.byref(kart.guid), ct.byref(parametre), None)


def tara(bekle: float = TARAMA_SURESI) -> RadarSonucu:
    """Wi-Fi kartlarını tarar, GSB adlı ağların yayıncılarını sıralı döndürür."""
    try:
        with _Wlan() as w:
            for kart in w.kartlar:
                w.dll.WlanScan(w.tutamac, w.ct.byref(kart.guid), None, None, None)
            time.sleep(bekle)
            sonuc: list[Yayinci] = []
            for kart in w.kartlar:
                sonuc.extend(w.yayincilar(kart))
            return RadarSonucu(sirala(sonuc))
    except _WlanHatasi as hata:
        return RadarSonucu(hata=str(hata))


def gec(bssid: str) -> tuple[bool, str]:
    """DENEYSEL: kayıtlı GSBWIFI profiliyle belirli bir yayıncıya bağlanmayı dener.

    Windows'tan yalnız bu yayıncıyı kullanmasını ister; hiçbir ayar kalıcı olarak değişmez.
    Bu isteği uygulayıp uygulamamak Wi-Fi kartının sürücüsüne kalmıştır (ör. MediaTek MT7921
    yok saydı). Sonuç her zaman kartın gerçek durumuna bakılarak bildirilir.
    """
    try:
        with _Wlan() as w:
            for kart in w.kartlar:
                bagli = w.bagli(kart)
                profil = gsb_profili(w.profiller(kart), bagli[0] if bagli else None)
                if profil is None:
                    continue
                if bagli and bagli[1] == bssid:
                    return True, "Zaten bu yayıncıya bağlısınız."
                if w.baglan(kart, profil, bssid) != 0:
                    return False, "Windows bu yayıncıya geçişi kabul etmedi."
                basla = time.monotonic()
                yanlis_basladi = None
                while time.monotonic() - basla < GECIS_BEKLEME:  # yalnız bilgisayarın kendi durumuna bakılır
                    time.sleep(0.5)
                    simdi = w.bagli(kart)
                    if simdi and simdi[1] == bssid:
                        return True, "Yayıncı değiştirildi."
                    if simdi and simdi[1] != _BOS_BSSID:
                        yanlis_basladi = yanlis_basladi or time.monotonic()
                        if time.monotonic() - yanlis_basladi >= YANLIS_YAYINCI:
                            break
                    else:
                        yanlis_basladi = None
                return False, ("Wi-Fi kartınız bu geçişe izin vermedi; Windows kendi seçtiği "
                               "yayıncıya bağlandı. Bu bazı kartlarda böyledir, programdan "
                               "değiştirilemez.")
            return False, "Bu bilgisayarda kayıtlı GSBWIFI ağı yok. Önce GSBWIFI'ye bir kez bağlanın."
    except _WlanHatasi as hata:
        return False, str(hata)
