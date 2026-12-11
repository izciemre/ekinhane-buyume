# NVR Yedekleme — Masaüstü Uygulaması (v4)

Ağdaki **Dahua**, **Hikvision**, **Milesight** (ONVIF), **Xiongmai/XMEye** ve **Neutron** kayıt cihazlarını (NVR/DVR/XVR) bulup tüm yapılandırma
bilgilerinin yedeğini alan Windows masaüstü uygulaması. Eski komut satırı aracının
(`NVR_Yedekleme.exe` v3) tüm işlevleri korunmuştur; aynı yedek formatını üretir ve eski
`nvr_yapilandirma.json` / `kamera_sifreleri.json` dosyalarını okur.

## Ne yapar?

| İşlev | Ayrıntı |
|---|---|
| **Ağ taraması** | Dahua (DHIP, UDP 37810) ve Hikvision (SADP, UDP 37020) keşfi paralel yapılır (~4 sn). Kayıt cihazları otomatik seçilir; kameralar ayrıca listelenebilir. |
| **IP ile ekleme** | Farklı ağdaki / VPN arkasındaki cihaz IP ve port ile eklenir, marka otomatik tespit edilir. |
| **Yedeklenen bilgiler** | Cihaz bilgisi (model, seri no, yazılım), ağ ayarları (NIC, bonding, DNS), ekli kameralar (IP, port, protokol, kullanıcı, durum; Hikvision'da şifre), diskler (kapasite, doluluk, sağlık), disk grupları, RAID. |
| **Çıktılar** | `Rapor_<model>_<ip>.xlsx` (biçimli tek sayfa rapor), Dahua için NVR'a geri yüklenebilir `RemoteConfig_*.csv`, Hikvision için kamera CSV'si, `ham/` klasöründe cihazın ham yanıtları, hepsini içeren `Yedek_*.zip`. |
| **Aylık otomatik yedek** | Windows Görev Zamanlayıcı'ya SYSTEM olarak kaydedilir: oturum açık olmasa da çalışır, PC o gün kapalıysa açılışta telafi eder. Şifreler Windows DPAPI ile o bilgisayara özel şifrelenir. |
| **Çoklu şifre / şifre defteri** | Her cihazın şifresi farklıysa 'Toplu Şifre' penceresinden alt alta girin ve cihaza bağlanarak test edin. Girilen şifreler bu bilgisayara özel şifrelenerek (DPAPI) hatırlanır; sonraki taramada otomatik dolu gelir. |
| **Sürekli ping** | Cihaz veya kameraya sağ tıklayıp 'Ping at' (ya da 'Ping' butonu): pencere kapatılana kadar `ping -t` çalışır; kayıp yüzdesi ve süreler canlı gösterilir. Birden çok cihaz aynı anda izlenebilir. |
| **Web'de aç** | Seçili cihazın web arayüzünü tarayıcıda açar (`http://ip:port`, 443 ise https). |
| **IP değiştir / sıralı IP** | Tek cihazın IP'sini değiştirin veya Ctrl/Shift ile birden çok satır seçip başlangıç IP'sinden itibaren sıralı IP verin (dolu IP'ler atlanır, ping ile boşluk kontrolü yapılır). Dahua: configManager setConfig, Hikvision: ISAPI. Yanlış cihaz değişmesin diye önce MAC adresi doğrulanır. |
| **IP çakışması uyarısı** | Aynı IP'yi kullanan cihazlar (veya bilgisayarın kendi IP'si) tabloda kırmızı satırla ve üstte uyarı şeridiyle gösterilir. |
| **Sistem tepsisi** | Program saatin yanındaki bildirim alanında çalışır: pencere kapatılınca tepside kalır (Ayarlar'dan değiştirilebilir), Windows açılınca tepside başlayabilir (kurulumda veya Ayarlar'da seçilir). Zamanlanmış otomatik yedek bitince Windows bildirimi gösterir; tepsi menüsünden otomatik yedek elle başlatılabilir. Program ikinci kez açılırsa yeni kopya başlamaz, mevcut pencere öne gelir. |
| **Mail bildirimi** | Otomatik yedek bitince sonuç özeti ve her cihazın yedek zip'i (Excel/PDF rapor, ham ayarlar, kamera listesi) kendi mail hesabınızla (firma maili, Gmail, Office 365, Yandex — SMTP) gönderilir. "Her yedekten sonra" veya "yalnızca sorun olunca" seçilebilir. Gönderilemezse saklanır, sonraki yedekte / tepside yarım saatte bir tekrar denenir. Yedekleme sayfasından elle de "Maille Gönder" yapılabilir. Gmail ve Office 365'te uygulama şifresi gerekir. |
| **Sağlık kontrolü** | Yedek sırasında otomatik denetim: bağlı olmayan kamera, arızalı/dolu disk, bozuk RAID. Sonuç ekranında ve PDF'te özetlenir. |
| **PDF raporu** | Excel'in yanında müşteriye verilebilecek tek/çok sayfalık PDF (sağlık kutusu + cihaz/kamera/disk tabloları). |
| **Yedek karşılaştırma** | Aynı cihazın iki yedeğini karşılaştırıp neyin değiştiğini gösterir: eklenen/çıkan kamera, IP değişikliği, firmware, disk sağlığı. |
| **Lokasyonlar** | Tüm firma/lokasyonların son yedek durumu tek ekranda; uzun süredir yedek alınmayanlar işaretlenir. |
| **Otomatik temizlik** | Her cihazda 'en çok N yedek tut' ve/veya 'M günden eskiyi sil' — disk dolmasın diye. |
| **Yedek geçmişi** | Alınmış tüm yedekler listelenir; Excel raporu / klasör tek tıkla açılır. |

## Kurulum

`NVR_Yedekleme_Setup_<sürüm>.exe` dosyasını çalıştırın → **İleri → İleri → Kur → Son**.

- Program `C:\Program Files\NVR Yedekleme` klasörüne kurulur; masaüstü ve Başlat menüsü kısayolu oluşur.
- Yedekler ve ayarlar tüm kullanıcıların erişebildiği **`C:\Users\Public\Documents\NVR Yedekleme`**
  (Belgeler → Ortak Belgeler) klasörüne kaydedilir. Başlat menüsünde "Yedek Klasörü" kısayolu vardır.
- Yeni sürüm kurulunca eskisinin üzerine güncellenir; ayarlar ve yedekler korunur.
- **Ayarlar → Uygulamalar** (veya Denetim Masası → Program Kaldır) ile kaldırılabilir. Kaldırma
  aylık otomatik görevi de siler, **yedekleri silmez**.
- Windows 10 veya üstü (64-bit) gerekir. Setup imzasız olduğu için ilk açılışta SmartScreen uyarısı
  çıkabilir: **Ek bilgi → Yine de çalıştır**.

## Kullanım

1. **Cihazlar** → *Ağı Tara* (veya *IP ile Ekle*).
2. Firma/lokasyon, kullanıcı adı ve şifreyi girin. Şifresi farklı cihaz varsa tablodaki
   Kullanıcı/Şifre hücresine çift tıklayın.
3. *Seçilenleri Yedekle* → **Yedekleme** sayfasında ilerleme, sonuç ve log görünür.
4. Her ay otomatik alınsın istiyorsanız *Aylık Otomatik Yedeğe Ekle* → gün/saat → *Kaydet ve Görevi Kur*
   (yönetici yetkisi ister; program gerekirse kendini yönetici olarak yeniden açar).

## Her bilgisayarda aynı görünüm

- Arayüz Qt (PySide6) Fusion stiliyle, sabit renk paletiyle çizilir; Windows'un açık/koyu teması
  veya sürümü görünümü değiştirmez.
- **Yazı tipi (Noto Sans) uygulamanın içine gömülüdür**; bilgisayarda hangi yazı tiplerinin
  kurulu olduğu önemli değildir. Tüm Türkçe karakterler bu yazı tipinde vardır; arayüzde yazı
  tipinde olmayan hiçbir sembol kullanılmaz (testle kontrol edilir).
- Simgeler kod ile çizilir (emoji / sistem simgesi yok).
- %100, %125 ve %150 ekran ölçeklemesinde ve 1366×768 gibi küçük ekranlarda denenmiştir; pencere
  ekrana sığacak boyutta açılır, tablo sütunları okunamayacak kadar daralmaz.

## Derleme

Setup, GitHub Actions ile Windows üzerinde otomatik üretilir
(`.github/workflows/nvr-yedekleme.yml`): `NvrYedekleme/` altında her push'ta testler çalışır,
PyInstaller ile uygulama derlenir, Inno Setup ile kurulum dosyası oluşturulur ve sessiz
kurulum/kaldırma testi yapılır. **Actions → ilgili çalışma → Artifacts → NVR_Yedekleme_Setup**
altından indirilir. `nvr-v4.0.0` gibi bir etiket push'lanırsa Setup ayrıca bir GitHub Release'e eklenir.

### Elle derleme (Windows)

Python 3.12 ve [Inno Setup 6](https://jrsoftware.org/isdl.php) kurulu olmalı:

```bat
build\derle.bat
```

### Geliştirme

```bash
pip install -r requirements-build.txt
python -m pytest -q tests        # sahte Dahua/Hikvision sunucusuyla uçtan uca testler
python main.py                   # arayüz
python main.py --otomatik        # arayüzsüz aylık yedek (zamanlanmış görevin çağırdığı)
```

## Proje yapısı

```
main.py                     giriş noktası (arayüz / --otomatik)
nvr_yedekleme/
  kesif.py                  ağ taraması (DHIP / SADP), marka tespiti
  toplayicilar.py           cihazdan veri çekme (CGI / ISAPI) ve ayrıştırma, Dahua CSV
  rapor.py                  Excel raporu
  yedekleme.py              yedekleme akışı, otomatik çalışma, geçmiş
  guvenli_depo.py           Windows DPAPI şifreleme
  zamanlayici.py            Windows Görev Zamanlayıcı
  yollar.py                 veri klasörü
  gui/                      arayüz (PySide6)
  gui/fontlar/              gömülü Noto Sans yazı tipleri (SIL OFL 1.1)
build/kurulum.iss           Inno Setup kurulum betiği
tests/                      sahte NVR sunucusu + testler
```



## Xiongmai / XMEye (ONVIF'siz ucuz DVR/NVR) ve Neutron

Piyasadaki isimsiz/ucuz birçok DVR-NVR-XVR **Xiongmai (XMEye / "Sofia")** tabanlıdır ve
**ONVIF desteklemez**; bunlar TCP **34567** portundan kendi protokolleriyle (DVRIP) konuşur.
Bu cihazlar artık desteklenir:

- **Bağlanma:** DVRIP protokolü (açık kaynak MIT/CC0 spesifikasyonlarından temiz yeniden yazıldı).
  Yalnızca okuma/yedek — hiçbir ayar değiştirilmez.
- **Yedeklenen bilgiler:** cihaz bilgisi (model, seri no, firmware, kanal), ağ ayarları
  (IP/maske/geçit/DNS/MAC/portlar), kanal/kamera listesi, diskler, kullanıcılar ve tüm
  yapılandırma bölümlerinin ham JSON'u (config yedeği).
- **Eklemek:** Taramada otomatik bulunmazsa **IP ile Ekle → "Xiongmai / XMEye"** ile IP'yi girin.

**Neutron** cihazları Dahua OEM'idir (aynı CGI API'si); Dahua modülüyle yedeklenir. IP ile
eklerken **Neutron** (veya Dahua) seçebilirsiniz. Aynı şekilde **Amcrest** = Dahua.

## Milesight / ONVIF cihazları

Milesight NVR ve kameraları (ve diğer ONVIF uyumlu cihazlar) **ONVIF** standardı üzerinden
desteklenir:

- **Keşif:** WS-Discovery (UDP 3702) — ağ taramasında otomatik bulunur.
- **Yedeklenen bilgiler:** cihaz bilgisi (üretici, model, seri no, firmware), ağ ayarları
  (IP, maske, ağ geçidi, DNS, NTP, MAC, hostname, HTTP/RTSP portları), kanal/kamera listesi
  (kodek, çözünürlük, FPS, bit hızı) ve kullanıcı adları. Çekilen tüm ONVIF yanıtlarının ham
  XML'i de zip içine kaydedilir.
- **ONVIF'in sınırı:** Standart olduğu için disk/RAID durumu, kayıt planları ve markaya özel
  ayrıntılar ONVIF'te yoktur (bunlar yalnızca Dahua/Hikvision'ın kendi API'lerinde alınır).

**Cihazda ONVIF açık olmalı:** Milesight NVR/kamera arayüzünde ONVIF etkinleştirilmeli ve
gerekiyorsa bir ONVIF kullanıcısı tanımlanmalıdır. Yedeklemede o kullanıcı adı/şifresi kullanılır.

## v3 (komut satırı) → v4 farkları

- Komut satırı menüsü yerine tam masaüstü arayüzü; işlemler arka planda, pencere donmaz.
- Dahua ve Hikvision taraması paralel (yarı süre).
- Erişilemeyen cihaz anında hata verir (v3'te her uç için 15 sn zaman aşımı beklenirdi).
- Zip dosyasının kendi içine yazılması hatası düzeltildi.
- Yedekler firma adına göre alt klasörlere ayrılır.
- Mail gönderimi kaldırıldı (API anahtarı artık exe'de yok); yedekler yalnızca yerel klasöre kaydedilir.
- Kamera şifreleri arayüzden düzenlenir.
- Zamanlanmış görev veri klasörünü parametre olarak alır (exe taşınsa da ayarlar karışmaz).
- Yönetici yetkisi gerekince program kendini UAC ile yeniden açabilir.
