# EkinAds — Büyüme Paneli (ilk sürüm)

EkinHane için Trendyol ve Hepsiburada satışlarını gerçek maliyetlerle birleştiren panel.
Reklam platformlarına henüz **yazmaz**; önce ölçüm (bkz. `docs/PROJE_PROMPT.md`).

## Sayfalar

| Sayfa | Ne yapar |
|---|---|
| **Büyüme** | Bu ay çıkan paket / hedef (80), gerçekleşen kâr, nakit sabit gider, başa baş paket sayısı |
| **Fiyat & Set** | Kanal, fiyat, adet ve desiye göre sipariş kârı, reklam tavanı, başa baş ROAS, fiyat testi eşiği |
| **Ürün Sağlığı** | Lisans/marka riski, 330 ml, boş termin, az görsel, reklama uygunluk |
| **Veri Yükle** | Trendyol hakediş Excel'i, Trendyol ve Hepsiburada ürün listesi Excel'leri |
| **Ayarlar** | Paket hedefi, korunacak kâr, ürün birim maliyetleri, sabit giderler |

## Çalıştırma

```bash
cd src/EkinAds
dotnet test
dotnet run --project EkinAds.Web
```

Gereksinim: .NET 10 SDK. Veriler varsayılan olarak `EkinAds.Web/App_Data/` altında JSON tutulur ve git'e girmez; `DataDir` ortam değişkeniyle başka klasör (ör. OneDrive) verilebilir.

Windows'ta kurulum ve iki bilgisayarda kullanım: `docs/KURULUM.md` · Başlatma: `baslat.bat`

## Yapı

- `EkinAds.Core` — kâr hesabı (`OrderCalculator`), kanal kuralları ve DHL desi tablosu (`Settings.cs`), Excel içe aktarma (`Importers.cs`), ürün sağlığı (`ListingHealth.cs`), ay özeti (`MonthlySummary.cs`)
- `EkinAds.Web` — Blazor Server panel
- `EkinAds.Tests` — gerçek fatura/hakediş rakamlarıyla doğrulanan testler
