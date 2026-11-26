# NVR Yedekleme — Masaüstü Uygulaması (v4)

Ağdaki **Dahua** ve **Hikvision** kayıt cihazlarını (NVR/DVR/XVR) bulup tüm yapılandırma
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
| **Yedek geçmişi** | Alınmış tüm yedekler listelenir; Excel raporu / klasör tek tıkla açılır. |

## Kullanım

1. `NVR_Yedekleme.exe`'yi yazılabilir bir klasöre koyup çalıştırın (kurulum gerekmez).
2. **Cihazlar** → *Ağı Tara* (veya *IP ile Ekle*).
3. Firma/lokasyon, kullanıcı adı ve şifreyi girin. Şifresi farklı cihaz varsa tablodaki
   Kullanıcı/Şifre hücresine çift tıklayın.
4. *Seçilenleri Yedekle* → **Yedekleme** sayfasında ilerleme, sonuç ve log görünür.
5. Her ay otomatik alınsın istiyorsanız *Aylık Otomatik Yedeğe Ekle* → gün/saat → *Kaydet ve Görevi Kur*
   (yönetici yetkisi ister; program gerekirse kendini yönetici olarak yeniden açar).

Veriler exe'nin yanındaki klasöre yazılır (`nvr_yedekler\<firma>\<tarih>_<ip>\`). Exe yazılamayan
bir yerdeyse (ör. Program Files) `C:\ProgramData\NVR Yedekleme` kullanılır.

## Her bilgisayarda aynı görünüm

Arayüz Qt (PySide6) ile yazıldı; Fusion stili, sabit renk paleti ve kendi çizilen simgeler
kullanılır. Windows 10/11, açık/koyu tema ve ekran ölçeği (DPI) fark etmeksizin aynı görünür.
Exe tek dosyadır; Python veya başka bir şey kurmak gerekmez. **Windows 10 veya üstü** gerekir.

## Derleme

Exe, GitHub Actions ile Windows üzerinde otomatik derlenir
(`.github/workflows/nvr-yedekleme.yml`): `NvrYedekleme/` altında her push'ta testler çalışır,
exe üretilir ve **Actions → ilgili çalışma → Artifacts → NVR_Yedekleme** altından indirilir.
`nvr-v4.0.0` gibi bir etiket push'lanırsa exe ayrıca bir GitHub Release'e eklenir.

### Elle derleme (Windows)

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
tests/                      sahte NVR sunucusu + testler
```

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
