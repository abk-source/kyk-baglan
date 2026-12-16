"""Bağlantıyı izleyen ve gerekince giriş yapan döngü.

Her `tur()` bir kez internete bakar, gerekiyorsa portala giriş yapar ve
bir sonraki kontrole kadar kaç saniye beklenmesi gerektiğini döner.
Portala asla art arda/paralel istek atılmaz: başarısız denemelerde bekleme
15 → 30 → 60 → 120 sn diye artar. Bağlıyken kota 5 dakikada bir okunur.
"""
from __future__ import annotations

import threading
import time
from typing import Callable
from urllib.parse import urlparse

from .internet import AgDurumu
from .portal import GirisSonucu, Kota

KONTROL_ARALIGI = 30
BEKLEMELER = (15, 30, 60, 120)
KOTA_ARALIGI = 300  # portal kotayı 5 dakikada bir günceller; daha sık okumak boşuna

# Kullanıcıya gösterilen durum metinleri
BAGLI = "Bağlı"
BAGLANIYOR = "Bağlanıyor…"
CEVAP_YOK = "Portal cevap vermiyor"
HATALI_SIFRE = "Hatalı şifre"
BASKA_CIHAZ = "Başka cihaz bağlı"
INTERNET_YOK = "İnternet yok"
GSB_DEGIL = "Bu ağ GSB değil"
FORM_DEGISMIS = "Portal sayfası değişmiş"
HESAP_EKSIK = "Hesap bilgisi eksik"


def _gsb_mi(url: str | None) -> bool:
    """Yönlendirme yoksa (None) GSB varsayılır; giriş zaten yalnız GSB adresine yapılır."""
    if not url:
        return True
    host = (urlparse(url).hostname or "").lower()
    return host == "gsb.gov.tr" or host.endswith(".gsb.gov.tr")


class Baglayici:
    def __init__(
        self,
        kullanici: str,
        sifre_getir: Callable[[], str | None],
        bildir: Callable[[str, Kota | None], None],
        baska_cihaz_sor: Callable[[], bool],
        *,
        internet_kontrol=None,
        giris_yap=None,
        kota_oku=None,
        diger_oturumu_kapat=None,
        oturum=None,
        saat: Callable[[], float] = time.monotonic,
    ):
        self.kullanici = kullanici
        self._sifre_getir = sifre_getir
        self._bildir = bildir
        self._baska_cihaz_sor = baska_cihaz_sor

        # Varsayılanlar gerçek modüllerden gelir; testler sahtelerini verir.
        if internet_kontrol is None:
            from .internet import internet_kontrol
        if giris_yap is None or kota_oku is None or diger_oturumu_kapat is None:
            from . import portal
            giris_yap = giris_yap or portal.giris_yap
            kota_oku = kota_oku or portal.kota_oku
            diger_oturumu_kapat = diger_oturumu_kapat or portal.diger_oturumu_kapat
        if oturum is None:
            import requests
            oturum = requests.Session()

        self._internet_kontrol = internet_kontrol
        self._giris_yap = giris_yap
        self._kota_oku = kota_oku
        self._diger_oturumu_kapat = diger_oturumu_kapat
        self._oturum = oturum
        self._saat = saat
        self._kota_zamani: float | None = None  # kota en son ne zaman okundu

        self._kilit = threading.Lock()
        self._deneme = 0          # art arda başarısız deneme sayısı
        self._beklemede = False   # True: kullanıcı "Bağlan"a basana kadar giriş denenmez
        self._son_kota: Kota | None = None
        self._uyandir = threading.Event()
        self._dur = threading.Event()

    # --- dışarıdan çağrılanlar ---------------------------------------------
    def simdi_baglan(self) -> None:
        """Kullanıcı 'Bağlan'a bastı: duraklatmayı kaldır, beklemeyi sıfırla, hemen dene."""
        self._beklemede = False
        self._deneme = 0
        self._uyandir.set()

    def durdur(self) -> None:
        self._dur.set()
        self._uyandir.set()

    def calistir(self) -> None:
        """Arka plan iş parçacığında çalışır; durdur() çağrılınca biter."""
        while not self._dur.is_set():
            bekle = self.tur()
            self._uyandir.wait(bekle)
            self._uyandir.clear()

    # --- tek tur -------------------------------------------------------------
    def tur(self) -> float:
        if not self._kilit.acquire(blocking=False):
            return KONTROL_ARALIGI  # zaten bir tur çalışıyor
        try:
            return self._tur()
        finally:
            self._kilit.release()

    def _tur(self) -> float:
        durum, url = self._internet_kontrol(self._oturum)

        if durum is AgDurumu.ONLINE:
            self._deneme = 0
            simdi = self._saat()
            if self._kota_zamani is None or simdi - self._kota_zamani >= KOTA_ARALIGI:
                self._kotayi_yenile()
            self._bildir(BAGLI, self._son_kota)
            return KONTROL_ARALIGI
        if durum is AgDurumu.YOK:
            self._bildir(INTERNET_YOK, None)
            return KONTROL_ARALIGI

        # Portal arkasındayız
        if not _gsb_mi(url):
            self._bildir(GSB_DEGIL, None)
            return KONTROL_ARALIGI
        if self._beklemede:
            return KONTROL_ARALIGI
        sifre = self._sifre_getir()
        if not self.kullanici or not sifre:
            self._bildir(HESAP_EKSIK, None)
            return KONTROL_ARALIGI

        self._bildir(BAGLANIYOR, None)
        try:
            sonuc = self._giris_yap(self._oturum, self.kullanici, sifre)
        except Exception:  # beklenmedik hata döngüyü öldürmesin
            sonuc = GirisSonucu.CEVAP_YOK

        if sonuc is GirisSonucu.BASKA_CIHAZ:
            if not self._baska_cihaz_sor():
                self._beklemede = True
                self._bildir(BASKA_CIHAZ, None)
                return KONTROL_ARALIGI
            try:
                sonuc = self._diger_oturumu_kapat(self._oturum)
            except Exception:
                sonuc = GirisSonucu.CEVAP_YOK

        if sonuc is GirisSonucu.BASARILI:
            self._deneme = 0
            self._kotayi_yenile()
            self._bildir(BAGLI, self._son_kota)
            return KONTROL_ARALIGI
        if sonuc is GirisSonucu.HATALI_SIFRE:
            self._beklemede = True  # hesap kilitlenmesin diye tekrar denemez
            self._bildir(HATALI_SIFRE, None)
            return KONTROL_ARALIGI
        if sonuc is GirisSonucu.GSB_DEGIL:
            self._bildir(GSB_DEGIL, None)
            return KONTROL_ARALIGI

        mesaj = FORM_DEGISMIS if sonuc is GirisSonucu.FORM_BULUNAMADI else CEVAP_YOK
        self._bildir(mesaj, None)
        bekle = BEKLEMELER[min(self._deneme, len(BEKLEMELER) - 1)]
        self._deneme += 1
        return bekle

    def _kotayi_yenile(self) -> None:
        """Kotayı portaldan okur. Okunamazsa (portal meşgul, GSB dışı ağ) eldeki değer kalır."""
        self._kota_zamani = self._saat()
        try:
            yeni = self._kota_oku(self._oturum)
        except Exception:  # kota okunamasa da bağlıyız
            yeni = None
        if yeni is not None:
            self._son_kota = yeni
