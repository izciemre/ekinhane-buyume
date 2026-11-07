# EkinAds paneli — Windows kurulumu (ev + iş yeri bilgisayarı)

Bu adımlar her iki bilgisayarda da **bir kez** yapılır. Codex'e olduğu gibi verilebilir.

## 1. Gerekli programlar (PowerShell)

```powershell
winget install Microsoft.DotNet.SDK.10
winget install Git.Git
```

Kurulumdan sonra PowerShell'i kapatıp yeniden aç. Kontrol: `dotnet --version` → 10.x

## 2. Projeyi indir

Repo gizli olduğu için ilk seferde GitHub girişi istenir (tarayıcıda açılır, onayla).

```powershell
cd $HOME\Documents
git clone -b claude/compassionate-mccarthy-3qh6v1 https://github.com/izciemre/ekinhane-buyume.git
```

## 3. Paneli aç

`Belgeler\ekinhane-buyume\src\EkinAds\baslat.bat` dosyasına çift tıkla.
İlk açılış 1–2 dakika sürebilir. Tarayıcıda **http://localhost:5080** açılır.
Kolaylık için `baslat.bat` dosyasının masaüstüne kısayolunu oluştur.

Kapatmak için siyah pencereyi kapat.

## 4. İki bilgisayarda aynı veri

- Panel verileri **OneDrive\EkinAds-Veri** klasörüne kaydeder (OneDrive yoksa Belgeler\EkinAds-Veri).
- İki bilgisayarda **aynı Microsoft hesabıyla OneDrive açık** olursa veriler otomatik eşitlenir.
- **Aynı anda iki bilgisayarda kullanma.** Bilgisayar değiştirdiğinde Veri Yükle sayfasındaki
  **"Diğer bilgisayardaki değişiklikleri yükle"** butonuna bas.
- OneDrive yerine Google Drive kullanılacaksa `baslat.bat` içindeki `DataDir` satırına o klasörün yolu yazılır.

Veriler (siparişler, ürünler, ayarlar) GitHub'a gitmez.

## 5. Güncelleme

Yeni özellik eklendiğinde `src\EkinAds\guncelle.bat` dosyasına çift tıkla, sonra paneli yeniden aç.

## Sorun olursa

| Belirti | Çözüm |
|---|---|
| `dotnet` tanınmıyor | PowerShell'i yeniden aç; olmazsa bilgisayarı yeniden başlat |
| Sayfa açılmıyor | Siyah pencerede hata var mı bak; 5080 portu doluysa `baslat.bat` içinde 5081 yap |
| Veriler diğer bilgisayarda yok | OneDrive'da EkinAds-Veri klasörü eşitlendi mi kontrol et, sonra "değişiklikleri yükle" |
