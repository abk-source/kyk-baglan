"""Keşif yardımcılarının testleri: kişisel bilgiler gerçekten siliniyor mu?"""
from kesif.sayfa_indir import giris_formunu_bul, gsb_adresi_mi
from kesif.temizle import GIZLI, Gizliler, kalan_sorunlar, sayfa_ozeti, temizle

G = Gizliler(kullanici="12345678901", sifre="Gizli+Sifre&9", ad_soyad="Işıl Çiğdem Yılmaz")


def test_sifre_ve_kodlanmis_halleri_silinir():
    metin = 'a Gizli+Sifre&9 b Gizli%2BSifre%269 d Gizli+Sifre&amp;9'
    temiz = temizle(metin, G)
    assert "Gizli" not in temiz
    assert "şifre" not in kalan_sorunlar(temiz, G)


def test_sayisal_kodlu_sifre_son_kontrolde_yakalanir():
    # '&#43;' gibi yazılmış bir şifreyi temizle() göremez; son kontrol görmeli ve kaydı durdurmalı
    temiz = temizle("Gizli&#43;Sifre&amp;9", G)
    assert "şifre" in kalan_sorunlar(temiz, G)


def test_ad_soyad_turkce_buyuk_kucuk_silinir():
    temiz = temizle("Hoş geldiniz IŞIL ÇİĞDEM YILMAZ / ışıl yılmaz", G)
    assert temiz == f"Hoş geldiniz {GIZLI} {GIZLI} {GIZLI} / {GIZLI} {GIZLI}"


def test_isim_kelime_icinde_gecerse_dokunulmaz():
    # "Işıl" adı "Işıltı" kelimesini bozmamalı
    assert temizle("Işıltı", G) == "Işıltı"


def test_tc_eposta_telefon_cerez_silinir():
    metin = (
        "TC: 98765432109, e-posta ali.veli@ornek.com, tel 0532 123 45 67, "
        '<a href="/kota;jsessionid=ABCDEF123">kota</a>'
    )
    temiz = temizle(metin, Gizliler())
    for parca in ("98765432109", "ali.veli", "0532", "ABCDEF123"):
        assert parca not in temiz
    assert "jsessionid=XXXX" in temiz


def test_uzun_gizli_degerler_maskelenir_kota_kalir():
    metin = '<input type="hidden" name="javax.faces.ViewState" value="' + "A" * 60 + '"> Kalan: 20,95 GB'
    temiz = temizle(metin, Gizliler())
    assert 'name="javax.faces.ViewState" value="XXXX"' in temiz
    assert "20,95 GB" in temiz


def test_myinfo_kutusundaki_isim_her_zaman_silinir():
    # Portal ana sayfası ad-soyadı bu kutuda gösteriyor; kullanıcı adını farklı yazsa bile silinmeli
    metin = '<span class="myinfo">MEHMET ÖZ</span><span class="myinfosmall">4.0.5</span>'
    temiz = temizle(metin, Gizliler())
    assert temiz == f'<span class="myinfo">{GIZLI}</span><span class="myinfosmall">4.0.5</span>'


def test_myinfo_label_yurt_adi_silinir():
    # Gerçek sayfada yurt adı <label class="myinfo"> içinde ("Location : ... ÖĞRENCİ YURDU")
    metin = '<label class="myinfo">Location : ÖRNEK ÖĞRENCİ YURDU</label>'
    assert temizle(metin, Gizliler()) == f'<label class="myinfo">{GIZLI}</label>'


def test_kalan_sorunlar_html_kodlu_ismi_yakalar():
    # temizle() '&#304;' ile yazılmış ismi göremez; son kontrol görmeli ve kaydı durdurmalı
    temiz = temizle("YILMAZ &#304;&#350;IL", G)
    assert "ad-soyad" in kalan_sorunlar(temiz, G)


def test_kalan_sorunlar_degeri_degil_turu_doner():
    sorunlar = kalan_sorunlar("Gizli+Sifre&9", G)
    assert sorunlar == ["şifre"]


def test_gsb_adresi_kontrolu():
    assert gsb_adresi_mi("https://wifi.gsb.gov.tr/j_spring_security_check")
    assert not gsb_adresi_mi("http://wifi.gsb.gov.tr/giris")
    assert not gsb_adresi_mi("https://wifi.gsb.gov.tr.kotu.com/giris")


GIRIS_HTML = """
<html><head><title>GSB</title></head><body>
<form id="loginForm" method="POST" action="/j_spring_security_check">
  <input type="hidden" name="csrf" value="abc">
  <input type="text" name="j_username">
  <input type="password" name="j_password">
  <input type="checkbox" name="hatirla">
  <button type="submit" name="giris" value="1">Giriş</button>
</form></body></html>
"""


def test_giris_formunu_bul():
    form = giris_formunu_bul(GIRIS_HTML, "https://wifi.gsb.gov.tr/login.html")
    assert form["action"] == "https://wifi.gsb.gov.tr/j_spring_security_check"
    assert form["method"] == "post"
    assert form["kullanici_alani"] == "j_username"
    assert form["sifre_alani"] == "j_password"
    assert form["alanlar"] == {"csrf": "abc", "giris": "1"}
    assert form["uyarilar"] == []


def test_captcha_varsa_uyari_verir():
    html = GIRIS_HTML.replace('<input type="checkbox"', '<input type="text" name="captcha"><input type="checkbox"')
    form = giris_formunu_bul(html, "https://wifi.gsb.gov.tr/")
    assert form["uyarilar"]


def test_sifre_formu_yoksa_none():
    assert giris_formunu_bul("<html><form><input name='a'></form></html>", "https://wifi.gsb.gov.tr/") is None


def test_sayfa_ozeti_alan_adlarini_listeler_degerleri_degil():
    satirlar = "\n".join(sayfa_ozeti(GIRIS_HTML, "https://wifi.gsb.gov.tr/login.html"))
    assert "`j_password` (password)" in satirlar
    assert "`csrf` (hidden, değer uzunluğu 3)" in satirlar
    assert "abc" not in satirlar
