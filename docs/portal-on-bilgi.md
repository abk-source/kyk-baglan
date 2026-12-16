# GSB portalı: ön bilgi (DOĞRULANMADI)

Kaynak: GSB Pulse v2.0 (https://github.com/UruxUs/gsb-pulse, MIT) `core/portal.py`, 2026-12-16'da okundu.
Kod kopyalanmadı; yalnız portalın nasıl çalıştığı not edildi. Bu bilgiler Task 0'da yurtta
`kesif` araçlarıyla **doğrulanmadan** Task 3-4'e temel yapılmaz.

## Adresler
- Giriş sayfası: `https://wifi.gsb.gov.tr/login.html`
- Giriş isteği: `POST https://wifi.gsb.gov.tr/j_spring_security_check`
- Ana sayfa (kota): `https://wifi.gsb.gov.tr/index.html`
- Başka cihaz sayfası: `/maksimumCihazHakkiDolu.html`

## Giriş formu (JSF/PrimeFaces + Spring Security)
- Alanlar: `j_username` (TC), `j_password`, `submit=Giriş`, `javax.faces.ViewState` (giriş sayfasından)
- `login.html` başlığında kullanılmayan bir captcha betiği var. Captcha kontrolü `<head>`/`<script>`
  dışındaki metne bakmalı.
- Sonuç: 302 yönlendirmesi; adres "error/hata/fail" içeriyorsa hatalı şifre.
  Sayfa metinleri: "kullanıcı adı veya şifre hatalı", "bad credentials" vb.

## Ana sayfa / kota
- Giriş yapılmış sayfanın işareti: `id="mainPanel:kota"` ya da `id="servisUpdateForm"`.
- Ad-soyad: `<span class="myinfo">`. Portal sürümü: `<span class="myinfosmall">` (ör. 4.0.5).
- Kota `<td>` etiket–değer çiftleri hâlinde, paket paket:
  "Paket Tipi", "Toplam Kota (MB)", "Toplam Kalan Kota (MB)", "Başlangıç Tarihi",
  "Sona Erme Tarihi", "Kalan Kota Zamanı" (ör. "15 Gün 23 s 36 dk 24 sn"). İngilizce sürümü de var.
- Değerler **MB** cinsinden; `Kota` dataclass'ı GB tuttuğu için 1024'e bölünecek (Task 4'te karar).
- Birden fazla paket olabilir: genel + sosyal medya ("sosyal" geçen paket tipi).

## Başka cihaz
- Belirti: yönlendirme adresi ya da sayfa "maksimumCihazHakkiDolu" / "maksimum cihaz hakkı dolu".
- Sonlandırma: sayfadaki "Sonlandır" butonuna PrimeFaces AJAX POST'u
  (`javax.faces.partial.ajax=true`, `javax.faces.source=<buton id>`, `Faces-Request: partial/ajax`,
  form gizli alanları + ViewState). Cevapta `<redirect url="...">` olabilir.
- Sonlandırdıktan sonra yeniden girişten önce kısa bekleme (~1,5 sn) gerekebilir.
- Oturumu kapatma: `index.html` üzerindeki `servisUpdateForm` içindeki "Oturumu Sonlandır" butonu.

## GSB Pulse'tan bilerek ALMADIKLARIMIZ
- **Paralel / yarışan istekler** ("çift kapı yarışı", 6 denemeye kadar hızlı tekrar): CLAUDE.md kuralı.
- **SSL doğrulaması başarısız olunca doğrulamasız (`verify=False`) tekrar denemek:** Şifre, kimliği
  doğrulanmamış bir sunucuya gidebilir. KYK Bağlan bu durumda durur, şifre göndermez.
- **Başka cihazı sormadan atma ("Otomatik At") varsayılanı:** Bizde onay şart (tasarım belgesi).
- WARP / DNS değiştirme.
