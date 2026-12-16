"""Task 0, adım 2: giriş anını kaydeder. BUNU SİZ KENDİ TERMİNALİNİZDE ÇALIŞTIRIRSINIZ.

    py -m kesif.giris_kaydet          (ya da 3_kesif_giris.bat'a çift tıklayın)

Ne yapar:
1. Giriş sayfasını indirir, şifre formunu bulur. Form https://wifi.gsb.gov.tr'ye
   gitmiyorsa hiçbir şey sormadan durur.
2. Kullanıcı adınızı, şifrenizi (yazarken görünmez) ve ad-soyadınızı sorar.
   Ad-soyad yalnız kaydedilen sayfadan silmek için sorulur.
3. Onayınızla TEK bir giriş isteği gönderir (tekrar denemez).
4. Gelen sayfayı temizler (şifre, kullanıcı adı, TC, ad-soyad, çerezler -> XXXX),
   bir kez daha tarar; bir şey kalmışsa KAYDETMEZ.
5. tests/fixtures/<seçtiğiniz_ad>.html ve istek.md'ye özet yazar.

Şifre hiçbir dosyaya, ekrana ya da log'a yazılmaz; program bitince bellekten gider.
"""
from __future__ import annotations

import getpass
import sys
from urllib.parse import urljoin

import requests

from kesif.sayfa_indir import (
    giris_formunu_bul,
    giris_sayfasini_al,
    gsb_adresi_mi,
    istek_notu_ekle,
    kaydet,
    metni_al,
    yeni_oturum,
)
from kesif.temizle import Gizliler, kalan_sorunlar, sayfa_ozeti, temizle
from kyk_baglan import dns_yedek
from kyk_baglan.internet import AgDurumu, internet_kontrol

SECENEKLER = {
    "1": ("giris_basarili", "Doğru şifreyle normal giriş"),
    "2": ("hatali_sifre", "Bilerek YANLIŞ şifreyle giriş (hata sayfasını görmek için)"),
    "3": ("baska_cihaz", "Telefonunuz bağlıyken bilgisayardan giriş"),
}


def evet_mi(soru: str) -> bool:
    return input(f"{soru} (e/h): ").strip().lower() == "e"


def dosya_adi_sor() -> str | None:
    print("Ne kaydedelim?")
    for no, (_, aciklama) in SECENEKLER.items():
        print(f"  {no}) {aciklama}")
    secim = input("Seçim (1/2/3): ").strip()
    return SECENEKLER[secim][0] if secim in SECENEKLER else None


def calistir() -> int:
    if not sys.stdin.isatty():
        print("Bu script yalnız kendi terminalinizde, elle yazarak çalıştırılır.")
        return 1

    dosya_adi = dosya_adi_sor()
    if dosya_adi is None:
        print("Geçersiz seçim.")
        return 1

    dns_yedek.kur()
    oturum = yeni_oturum()
    durum, _ = internet_kontrol(oturum)
    if durum is AgDurumu.ONLINE and not evet_mi(
        "İnternet zaten var (portal girişi yapılmış olabilir). Yine de devam edilsin mi?"
    ):
        return 0

    try:
        ham_html, adres = giris_sayfasini_al(oturum)
    except requests.RequestException as hata:
        print(f"Portala ulaşılamadı ({type(hata).__name__}). Yurt ağına bağlı mısınız?")
        return 1

    form = giris_formunu_bul(ham_html, adres)
    if form is None:
        print("Sayfada şifre formu bulunamadı. Tarayıcı (F12) yöntemine geçelim.")
        return 1
    for uyari in form["uyarilar"]:
        print(f"Uyarı: {uyari}")
    if form["uyarilar"]:
        return 1
    if form["method"] != "post" or not gsb_adresi_mi(form["action"]):
        print(f"Form şifreyi güvenli GSB adresine POST etmiyor ({form['method']} {form['action']}).")
        print("Şifre gönderilmedi. Bu çıktıyı Claude'a gösterin.")
        return 1

    print(f"\nGiriş isteği şuraya gidecek: {form['action']}")
    print(f"Alanlar: kullanıcı=`{form['kullanici_alani']}`, şifre=`{form['sifre_alani']}`\n")

    kullanici = input("Kullanıcı adı (TC): ").strip()
    sifre = getpass.getpass("Şifre (yazarken görünmez): ")
    ad_soyad = input("Adınız soyadınız (yalnız kayıttan silmek için; kaydedilmez): ").strip()
    if not (kullanici and sifre and ad_soyad):
        print("Üç bilgi de gerekli. Hiçbir şey gönderilmedi.")
        return 1
    gizliler = Gizliler(kullanici=kullanici, sifre=sifre, ad_soyad=ad_soyad)
    del sifre

    if not evet_mi("Tek bir giriş isteği gönderilsin mi?"):
        print("Gönderilmedi.")
        return 0

    veri = dict(form["alanlar"])
    veri[form["kullanici_alani"]] = gizliler.kullanici
    veri[form["sifre_alani"]] = gizliler.sifre
    zincir: list[str] = []
    try:
        cevap = oturum.post(form["action"], data=veri, timeout=10, allow_redirects=False)
        zincir.append(f"POST {form['action']} → {cevap.status_code}")
        # Yönlendirmeleri elle, yalnız GET ile izliyoruz: şifre ikinci kez hiçbir yere gitmez.
        for _ in range(10):
            if not cevap.is_redirect:
                break
            sonraki = urljoin(cevap.url, cevap.headers.get("Location", ""))
            cevap = oturum.get(sonraki, timeout=10, allow_redirects=False)
            zincir.append(f"GET {sonraki} → {cevap.status_code}")
        sonuc_html = metni_al(cevap)
        son_adres = cevap.url
    except requests.RequestException as hata:
        print(f"Portal cevap vermedi ({type(hata).__name__}). Tekrar denemiyorum.")
        return 1
    finally:
        veri.clear()

    temiz = temizle(sonuc_html, gizliler)
    satirlar = [f"- Yönlendirme zinciri:"] + [f"  - `{temizle(z, gizliler)}`" for z in zincir]
    satirlar.append(f"- Oturumdaki çerez adları: {', '.join(sorted(set(oturum.cookies.keys()))) or '-'}")
    satirlar += sayfa_ozeti(temiz, temizle(son_adres, gizliler))

    sorunlar = kalan_sorunlar(temiz + "\n" + "\n".join(satirlar), gizliler)
    if sorunlar:
        print("KAYDEDİLMEDİ: temizlenen sayfada hâlâ şunlar var: " + ", ".join(sorunlar))
        print("Bunu Claude'a söyleyin (değerleri değil, yalnız bu mesajı).")
        return 1

    print(f"\nKaydedildi: {kaydet(dosya_adi + '.html', temiz)}")
    print(f"Özet yazıldı: {istek_notu_ekle(f'Giriş denemesi: {dosya_adi}', satirlar)}")
    print("Dosyayı Claude'a vermeden önce bir göz atın: adınız/TC'niz görünüyorsa söyleyin.")
    return 0


def main() -> int:
    try:
        return calistir()
    except KeyboardInterrupt:
        print("\nİptal edildi.")
        return 1
    except Exception as hata:  # ayrıntılı hata metni kişisel bilgi taşıyabilir; yalnız türünü yaz
        print(f"Beklenmeyen hata: {type(hata).__name__}. Hiçbir şey kaydedilmedi.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
