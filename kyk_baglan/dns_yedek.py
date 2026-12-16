"""DNS yedeği: yalnız wifi.gsb.gov.tr için, bağlı olunan ağın kendi DNS'ine sormak.

Neden: SplitWire, DNSCrypt, "güvenli DNS" gibi araçlar bütün DNS sorgularını dışarıdaki
sunuculara (Cloudflare, Google...) gönderir. wifi.gsb.gov.tr ise yalnız yurdun kendi DNS'inde
kayıtlıdır; bu yüzden bilgisayarda giriş sayfası "Sunucu bulunamadı" der.

Ne yapar: Windows adresi bulamazsa, YALNIZ wifi.gsb.gov.tr için ağın DHCP ile verdiği DNS
sunucusuna küçük bir soru gönderir ve gelen IP'ye bağlanır. Diğer hiçbir adrese dokunmaz;
sistem DNS ayarlarını değiştirmez.

Güvenlik: Bağlantı yine https://wifi.gsb.gov.tr adına kurulur ve sertifika bu ada göre
doğrulanır. DNS cevabı sahte olsa bile sertifika tutmayacağı için şifre gönderilmez.
"""
from __future__ import annotations

import ipaddress
import re
import secrets
import socket
import struct
from typing import Callable

PORTAL_ALAN_ADI = "wifi.gsb.gov.tr"
SORU_ZAMAN_ASIMI = 1.5


# --- DNS paketi (yalnız A kaydı sorusu) --------------------------------------------
def sorgu_paketi(ad: str, kimlik: int) -> bytes:
    baslik = struct.pack(">HHHHHH", kimlik, 0x0100, 1, 0, 0, 0)  # özyinelemeli sorgu, 1 soru
    soru = b"".join(bytes([len(p)]) + p.encode("ascii") for p in ad.split("."))
    return baslik + soru + b"\x00" + struct.pack(">HH", 1, 1)  # tür A, sınıf IN


def _adi_atla(paket: bytes, i: int) -> int:
    while True:
        uzunluk = paket[i]
        if uzunluk == 0:
            return i + 1
        if uzunluk & 0xC0 == 0xC0:  # sıkıştırılmış ad: 2 baytlık işaretçi
            return i + 2
        i += 1 + uzunluk


def cevabi_coz(paket: bytes, kimlik: int) -> str | None:
    """Cevaptaki ilk IPv4 adresi. Kimlik tutmazsa, hata varsa ya da paket bozuksa None."""
    try:
        pid, bayrak, soru_sayisi, cevap_sayisi, _, _ = struct.unpack(">HHHHHH", paket[:12])
        if pid != kimlik or not bayrak & 0x8000 or bayrak & 0x000F:
            return None
        i = 12
        for _ in range(soru_sayisi):
            i = _adi_atla(paket, i) + 4
        for _ in range(cevap_sayisi):
            i = _adi_atla(paket, i)
            tur, sinif, _, uzunluk = struct.unpack(">HHIH", paket[i:i + 10])
            i += 10
            if tur == 1 and sinif == 1 and uzunluk == 4:
                return socket.inet_ntoa(paket[i:i + 4])
            i += uzunluk
    except (struct.error, IndexError, OSError):
        return None
    return None


def _windows_dns_sor(ad: str, sunucu: str) -> str | None:
    """Windows'un kendi DNS fonksiyonu (DnsQuery_W) ile, belirli bir sunucuya sorar.

    Yurtta Python'un elle gönderdiği UDP paketlerine cevap gelmedi, Windows'unkine geldi;
    bu yüzden önce bu yol denenir.
    """
    try:
        import ctypes
        from ctypes import wintypes
    except ImportError:
        return None
    if not hasattr(ctypes, "WinDLL"):
        return None

    class IP4_ARRAY(ctypes.Structure):
        _fields_ = [("AddrCount", wintypes.DWORD), ("AddrArray", wintypes.DWORD * 1)]

    class DNS_RECORD(ctypes.Structure):
        pass

    DNS_RECORD._fields_ = [
        ("pNext", ctypes.POINTER(DNS_RECORD)),
        ("pName", wintypes.LPWSTR),
        ("wType", wintypes.WORD),
        ("wDataLength", wintypes.WORD),
        ("Flags", wintypes.DWORD),
        ("dwTtl", wintypes.DWORD),
        ("dwReserved", wintypes.DWORD),
        ("IpAddress", wintypes.DWORD),  # A kaydının verisi (birliğin ilk alanı)
    ]
    try:
        dnsapi = ctypes.WinDLL("dnsapi")
        sunucu_dizisi = IP4_ARRAY(1, (wintypes.DWORD * 1)(struct.unpack("<I", socket.inet_aton(sunucu))[0]))
        sonuc = ctypes.POINTER(DNS_RECORD)()
        bayraklar = 0x8 | 0x40  # önbelleği ve hosts dosyasını atla
        kod = dnsapi.DnsQuery_W(ad, 1, bayraklar, ctypes.byref(sunucu_dizisi), ctypes.byref(sonuc), None)
    except (OSError, AttributeError):
        return None
    if kod != 0 or not sonuc:
        return None
    try:
        kayit = sonuc
        while kayit:
            if kayit.contents.wType == 1:
                return socket.inet_ntoa(struct.pack("<I", kayit.contents.IpAddress))
            kayit = kayit.contents.pNext
        return None
    finally:
        dnsapi.DnsRecordListFree(sonuc, 1)


def dns_sor(ad: str, sunucu: str) -> str | None:
    """Tek bir DNS sunucusuna sorar: önce Windows'un DNS fonksiyonu, olmazsa elle UDP."""
    return _windows_dns_sor(ad, sunucu) or _udp_dns_sor(ad, sunucu)


def _udp_dns_sor(ad: str, sunucu: str) -> str | None:
    """Tek bir DNS sunucusuna UDP ile sorar. Cevap gelmezse None."""
    kimlik = secrets.randbelow(65536)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as soket:
        soket.settimeout(SORU_ZAMAN_ASIMI)
        try:
            soket.sendto(sorgu_paketi(ad, kimlik), (sunucu, 53))
            paket, kaynak = soket.recvfrom(512)
        except OSError:
            return None
    return cevabi_coz(paket, kimlik) if kaynak[0] == sunucu else None


# --- ağın DNS sunucuları -----------------------------------------------------------
def sunuculari_ayikla(degerler: list[str]) -> list[str]:
    """Kayıt defteri değerlerinden geçerli, yerel olmayan IPv4 adresleri (sıra korunur)."""
    sonuc: list[str] = []
    for deger in degerler:
        for parca in re.split(r"[\s,]+", deger or ""):
            try:
                ip = ipaddress.IPv4Address(parca)
            except ValueError:
                continue
            if not ip.is_loopback and str(ip) not in sonuc:
                sonuc.append(str(ip))
    return sonuc


def ag_dns_sunuculari() -> list[str]:
    """Windows'un ağ kartlarına DHCP ile verilen DNS sunucuları (yönetici izni gerekmez)."""
    try:
        import winreg
    except ImportError:
        return []
    degerler: list[str] = []
    yol = r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, yol) as ana:
            sira = 0
            while True:
                try:
                    alt = winreg.EnumKey(ana, sira)
                except OSError:
                    break
                sira += 1
                with winreg.OpenKey(ana, alt) as anahtar:
                    try:
                        degerler.append(winreg.QueryValueEx(anahtar, "DhcpNameServer")[0])
                    except OSError:
                        pass
    except OSError:
        return []
    return sunuculari_ayikla(degerler)


# --- socket.getaddrinfo sarmalayıcısı ------------------------------------------------
def yedekli_getaddrinfo(
    asil: Callable,
    sunucular_getir: Callable[[], list[str]],
    sor: Callable[[str, str], str | None],
) -> Callable:
    def getaddrinfo(host, port, *args, **kwargs):
        try:
            return asil(host, port, *args, **kwargs)
        except socket.gaierror:
            if not isinstance(host, str) or host.lower().rstrip(".") != PORTAL_ALAN_ADI:
                raise
            for sunucu in sunucular_getir():
                ip = sor(PORTAL_ALAN_ADI, sunucu)
                if ip:
                    return asil(ip, port, *args, **kwargs)
            raise

    getaddrinfo.kyk_yedek = True
    return getaddrinfo


def kur() -> None:
    """Programın başında bir kez çağrılır. İki kez çağrılırsa bir şey değişmez."""
    if getattr(socket.getaddrinfo, "kyk_yedek", False):
        return
    socket.getaddrinfo = yedekli_getaddrinfo(socket.getaddrinfo, ag_dns_sunuculari, dns_sor)
