"""Pencere (CustomTkinter) ve saat yanındaki simge (pystray).

İş parçacıkları (thread):
- Ana iş parçacığı: pencere. Tkinter'a YALNIZ buradan dokunulur.
- "baglayici": Baglayici.calistir() — interneti kontrol eder, gerekince giriş yapar.
- pystray'in kendi iş parçacığı: simge ve menüsü.
Diğer iş parçacıkları pencereye doğrudan dokunmaz; isteklerini `_kuyruk`a koyar,
pencere de 200 ms'de bir kuyruğu boşaltır.
"""
from __future__ import annotations

import queue
import sys
import threading
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk
import pystray

from . import ayarlar as ay
from . import dns_yedek, radar
from .acilis import acilista_baslat, calisan_program_yolu
from .baglayici import Baglayici
from .gorunum import SARI, durum_rengi, hesap_maskesi, kota_satirlari, simge_resmi

BASLIK = "KYK Bağlan"


def simge_dosyasi() -> Path:
    """.exe içinde PyInstaller dosyaları geçici bir klasöre (_MEIPASS) açar; yoksa proje klasörü."""
    kok = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return kok / "assets" / "simge.ico"


class Uygulama(ctk.CTk):
    def __init__(self, klasor=None):
        super().__init__()
        self.klasor = klasor or ay.varsayilan_klasor()
        self.ayarlar = ay.ayarlari_yukle(self.klasor)
        self._kuyruk: queue.Queue = queue.Queue()

        self.title(BASLIK)
        self.geometry("360x460")
        self.resizable(False, False)
        if simge_dosyasi().exists():
            # CustomTkinter ~200 ms sonra kendi simgesini koyar; bizimki ondan sonra gelsin
            self.after(300, lambda: self.iconbitmap(str(simge_dosyasi())))
        self._arayuzu_kur()

        self.baglayici = Baglayici(
            self.ayarlar.kullanici_adi,
            sifre_getir=self._sifre_getir,
            bildir=lambda durum, kota: self._kuyruk.put(("durum", durum, kota)),
            baska_cihaz_sor=self._baska_cihaz_sor,
        )
        self._simge = self._simge_kur()
        self.protocol("WM_DELETE_WINDOW", self.gizle)  # X: kapatma değil, gizleme

        threading.Thread(target=self.baglayici.calistir, daemon=True, name="baglayici").start()
        self.after(200, self._kuyrugu_isle)
        if not self.ayarlar.kullanici_adi:
            self.after(400, self.hesap_penceresi)

    # --- pencere düzeni --------------------------------------------------------
    def _arayuzu_kur(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self, text=BASLIK, font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, pady=(20, 6)
        )

        durum_satiri = ctk.CTkFrame(self, fg_color="transparent")
        durum_satiri.grid(row=1, column=0, pady=(0, 14))
        self._nokta = ctk.CTkLabel(durum_satiri, text="●", text_color=SARI, font=ctk.CTkFont(size=20))
        self._nokta.pack(side="left", padx=(0, 6))
        self._durum = ctk.CTkLabel(durum_satiri, text="Kontrol ediliyor…", font=ctk.CTkFont(size=16))
        self._durum.pack(side="left")

        ctk.CTkButton(
            self, text="Bağlan", height=56, font=ctk.CTkFont(size=20, weight="bold"),
            command=lambda: self.baglayici.simdi_baglan(),
        ).grid(row=2, column=0, padx=24, sticky="ew")

        kart = ctk.CTkFrame(self, corner_radius=12)
        kart.grid(row=3, column=0, padx=24, pady=18, sticky="ew")
        kart.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(kart, text="Kota", font=ctk.CTkFont(size=15, weight="bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=14, pady=(10, 4)
        )
        self._kota_degerleri = []
        for satir, (baslik, deger) in enumerate(kota_satirlari(None), start=1):
            ctk.CTkLabel(kart, text=baslik).grid(row=satir, column=0, sticky="w", padx=14, pady=2)
            etiket = ctk.CTkLabel(kart, text=deger, font=ctk.CTkFont(weight="bold"))
            etiket.grid(row=satir, column=1, sticky="e", padx=14, pady=2)
            self._kota_degerleri.append(etiket)
        ctk.CTkLabel(kart, text="").grid(row=4, column=0, pady=2)

        alt = ctk.CTkFrame(self, fg_color="transparent")
        alt.grid(row=4, column=0, padx=24, sticky="ew")
        alt.grid_columnconfigure(0, weight=1)
        self._hesap_yazisi = ctk.CTkLabel(alt, text=self._hesap_metni(), anchor="w")
        self._hesap_yazisi.grid(row=0, column=0, sticky="w")
        ctk.CTkButton(alt, text="Radar", width=72, command=self.radar_penceresi).grid(row=0, column=1, padx=(0, 8))
        ctk.CTkButton(alt, text="Hesap", width=72, command=self.hesap_penceresi).grid(row=0, column=2)

        self._acilis = ctk.CTkSwitch(self, text="Windows açılışında başlat", command=self._acilis_degisti)
        self._acilis.grid(row=5, column=0, padx=24, pady=14, sticky="w")
        if self.ayarlar.acilista_baslat:
            self._acilis.select()

    def _hesap_metni(self) -> str:
        kullanici = self.ayarlar.kullanici_adi
        return f"Hesap: {hesap_maskesi(kullanici)}" if kullanici else "Hesap girilmedi"

    # --- saat yanındaki simge --------------------------------------------------
    def _simge_kur(self) -> pystray.Icon:
        menu = pystray.Menu(
            pystray.MenuItem("Göster", lambda: self._kuyruk.put(("goster",)), default=True),
            pystray.MenuItem("Şimdi bağlan", lambda: self.baglayici.simdi_baglan()),
            pystray.MenuItem("Çıkış", lambda: self._kuyruk.put(("cikis",))),
        )
        simge = pystray.Icon("KYKBaglan", simge_resmi(SARI), BASLIK, menu)
        simge.run_detached()
        return simge

    # --- diğer iş parçacıklarından gelenler ------------------------------------
    def _sifre_getir(self) -> str | None:
        """Baglayici iş parçacığında çalışır. Şifre yalnız keyring'den okunur."""
        if not self.baglayici.kullanici:
            return None
        try:
            return ay.sifre_oku(self.baglayici.kullanici)
        except Exception:
            return None

    def _baska_cihaz_sor(self) -> bool:
        """Baglayici iş parçacığında çalışır: soruyu pencereye iletir, cevabı bekler."""
        cevaplandi = threading.Event()
        kutu: dict[str, bool] = {}
        self._kuyruk.put(("sor", cevaplandi, kutu))
        cevaplandi.wait()
        return kutu.get("cevap", False)

    def _kuyrugu_isle(self) -> None:
        while True:
            try:
                istek = self._kuyruk.get_nowait()
            except queue.Empty:
                break
            tur = istek[0]
            if tur == "durum":
                self._durumu_goster(istek[1], istek[2])
            elif tur == "sor":
                _, cevaplandi, kutu = istek
                self.goster()
                kutu["cevap"] = messagebox.askyesno(
                    "Başka cihaz bağlı",
                    "Hesabınızla başka bir cihaz bağlı.\n"
                    "O cihazın bağlantısını kesip bu bilgisayarı bağlayayım mı?",
                    parent=self,
                )
                cevaplandi.set()
            elif tur == "radar":
                self._radar_goster(istek[1], istek[2])
            elif tur == "radar_gecis":
                self._radar_gecis_bitti(istek[1], istek[2])
            elif tur == "goster":
                self.goster()
            elif tur == "cikis":
                self.cikis()
                return
        self.after(200, self._kuyrugu_isle)

    def _durumu_goster(self, durum: str, kota) -> None:
        renk = durum_rengi(durum)
        self._durum.configure(text=durum)
        self._nokta.configure(text_color=renk)
        for etiket, (_, deger) in zip(self._kota_degerleri, kota_satirlari(kota)):
            etiket.configure(text=deger)
        self._simge.icon = simge_resmi(renk)
        self._simge.title = f"{BASLIK} — {durum}"

    # --- kullanıcı eylemleri ---------------------------------------------------
    def hesap_penceresi(self) -> None:
        pencere = ctk.CTkToplevel(self)
        pencere.title("Hesap")
        pencere.geometry("320x250")
        pencere.resizable(False, False)
        pencere.transient(self)
        pencere.after(100, pencere.grab_set)  # açıkken ana pencereye tıklanmasın

        ctk.CTkLabel(pencere, text="Kullanıcı adı (TC)").pack(anchor="w", padx=20, pady=(16, 2))
        kullanici = ctk.CTkEntry(pencere)
        kullanici.insert(0, self.ayarlar.kullanici_adi)
        kullanici.pack(fill="x", padx=20)
        ctk.CTkLabel(pencere, text="Şifre").pack(anchor="w", padx=20, pady=(10, 2))
        sifre = ctk.CTkEntry(pencere, show="•")
        sifre.pack(fill="x", padx=20)
        uyari = ctk.CTkLabel(pencere, text="", text_color="#d0453a")
        uyari.pack(pady=(6, 0))

        def kaydet() -> None:
            k, s = kullanici.get().strip(), sifre.get()
            if not k or not s:
                uyari.configure(text="İkisini de doldurun.")
                return
            try:
                ay.sifre_kaydet(k, s)  # Windows Kimlik Bilgisi Yöneticisi
            except Exception:
                uyari.configure(text="Şifre Windows'a kaydedilemedi.")
                return
            self.ayarlar.kullanici_adi = k
            ay.ayarlari_kaydet(self.ayarlar, self.klasor)
            self.baglayici.kullanici = k
            self._hesap_yazisi.configure(text=self._hesap_metni())
            pencere.destroy()
            self.baglayici.simdi_baglan()

        ctk.CTkButton(pencere, text="Kaydet", command=kaydet).pack(pady=12)
        sifre.bind("<Return>", lambda _: kaydet())
        (sifre if self.ayarlar.kullanici_adi else kullanici).focus_set()

    def radar_penceresi(self) -> None:
        pencere = ctk.CTkToplevel(self)
        pencere.title("Radar")
        pencere.geometry("400x470")
        pencere.resizable(False, False)
        pencere.transient(self)
        pencere.gecis_dugmeleri = []
        pencere.son_mesaj = ""

        ctk.CTkLabel(pencere, text="Çevredeki GSBWIFI yayıncıları",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(16, 4))
        pencere.oneri = ctk.CTkLabel(pencere, text="", wraplength=360, justify="left")
        pencere.oneri.pack(padx=20, pady=(0, 8), fill="x")
        pencere.liste = ctk.CTkScrollableFrame(pencere, height=250)
        pencere.liste.pack(padx=16, fill="both", expand=True)
        pencere.liste.grid_columnconfigure(1, weight=1)
        pencere.dugme = ctk.CTkButton(pencere, text="Yeniden tara", command=lambda: self._radar_tara(pencere))
        pencere.dugme.pack(pady=(12, 2))
        ctk.CTkLabel(pencere, text="\"Bağlan\" deneyseldir: bazı Wi-Fi kartları izin vermez.",
                     font=ctk.CTkFont(size=11), text_color="gray").pack(pady=(0, 8))
        self._radar_tara(pencere)

    def _radar_tara(self, pencere) -> None:
        """Tarama ~4 saniye sürer; pencere donmasın diye ayrı iş parçacığında yapılır."""
        pencere.dugme.configure(state="disabled")
        pencere.oneri.configure(text="Taranıyor… (birkaç saniye)")

        def calis() -> None:
            sonuc = radar.tara()
            self._kuyruk.put(("radar", pencere, sonuc))

        threading.Thread(target=calis, daemon=True, name="radar").start()

    def _radar_goster(self, pencere, sonuc) -> None:
        if not pencere.winfo_exists():  # tarama bitmeden kapatıldıysa
            return
        pencere.dugme.configure(state="normal")
        for cocuk in pencere.liste.winfo_children():
            cocuk.destroy()
        pencere.gecis_dugmeleri = []
        if sonuc.hata:
            pencere.oneri.configure(text=sonuc.hata)
            return
        metin = radar.oneri(sonuc.yayincilar)
        if pencere.son_mesaj:
            metin = f"{pencere.son_mesaj}\n\n{metin}"
            pencere.son_mesaj = ""
        pencere.oneri.configure(text=metin)
        for satir, y in enumerate(sonuc.yayincilar):
            kalin = ctk.CTkFont(weight="bold") if y.bagli else None
            ctk.CTkLabel(pencere.liste, text=y.bant, width=56, anchor="w", font=kalin).grid(
                row=satir, column=0, sticky="w", padx=(4, 8), pady=3)
            cubuk = ctk.CTkProgressBar(pencere.liste, height=10)
            cubuk.set(y.sinyal / 100)
            cubuk.grid(row=satir, column=1, sticky="ew", pady=3)
            ctk.CTkLabel(pencere.liste, text=f"%{y.sinyal}", width=40, anchor="w", font=kalin).grid(
                row=satir, column=2, sticky="w", padx=(8, 4), pady=3)
            if y.bagli:
                ctk.CTkLabel(pencere.liste, text="bağlı", width=64, font=kalin).grid(
                    row=satir, column=3, padx=(4, 4), pady=3)
            else:
                dugme = ctk.CTkButton(pencere.liste, text="Bağlan", width=64, height=24,
                                      command=lambda b=y.bssid: self._radar_gec(pencere, b))
                dugme.grid(row=satir, column=3, padx=(4, 4), pady=3)
                pencere.gecis_dugmeleri.append(dugme)

    def _radar_gec(self, pencere, bssid: str) -> None:
        """Deneysel: seçilen yayıncıya geçmeyi dener (internet birkaç saniye kopar)."""
        for dugme in pencere.gecis_dugmeleri + [pencere.dugme]:
            dugme.configure(state="disabled")
        pencere.oneri.configure(text="Geçiliyor… İnternet birkaç saniye kopabilir.")

        def calis() -> None:
            sonuc = radar.gec(bssid)
            self._kuyruk.put(("radar_gecis", pencere, sonuc))

        threading.Thread(target=calis, daemon=True, name="radar_gecis").start()

    def _radar_gecis_bitti(self, pencere, sonuc: tuple[bool, str]) -> None:
        self.baglayici.simdi_baglan()  # bağlantı koptuysa portala yeniden giriş
        if not pencere.winfo_exists():
            return
        _, mesaj = sonuc
        pencere.son_mesaj = mesaj
        self._radar_tara(pencere)  # listeyi güncelle; mesaj tarama bitince de görünür

    def _acilis_degisti(self) -> None:
        etkin = bool(self._acilis.get())
        yol = calisan_program_yolu()
        if yol:
            try:
                acilista_baslat(etkin, yol)
            except OSError:
                messagebox.showerror(BASLIK, "Açılış ayarı değiştirilemedi.", parent=self)
                self._acilis.toggle()  # anahtarı eski hâline döndür
                return
        else:
            messagebox.showinfo(
                BASLIK, "Bu ayar .exe sürümünde etkinleşir. Tercihiniz kaydedildi.", parent=self
            )
        self.ayarlar.acilista_baslat = etkin
        ay.ayarlari_kaydet(self.ayarlar, self.klasor)

    def gizle(self) -> None:
        self.withdraw()

    def goster(self) -> None:
        self.deiconify()
        self.lift()
        self.focus_force()

    def cikis(self) -> None:
        self.baglayici.durdur()
        self._simge.stop()
        self.destroy()


def calistir() -> None:
    dns_yedek.kur()  # SplitWire/DNSCrypt varken bile wifi.gsb.gov.tr bulunabilsin
    ctk.set_appearance_mode("system")
    Uygulama().mainloop()
