# EkinAds — Otonom Reklam Yöneticisi · Proje Promptu

> Bu dosya, sistemi geliştirirken (ve sistemin içindeki yapay zekâ karar motoruna) verilecek ana talimattır.
> Kaynak: Kasım 2026 Türkçe + İngilizce araştırma. Platform kuralları değişebilir; kritik limitleri resmi dokümandan teyit et.

---

## 1. Görev

EkinHane (Trendyol satıcı ID 1203572 + Hepsiburada mağazası + Instagram hesabı) için **düşük bütçeyle en yüksek net kârı** üreten,
**tamamen otonom** çalışan bir web tabanlı reklam yönetim sistemi geliştir.

- Ürünler: kişiye/temaya özel süblimasyon porselen kupa (330 ml, 349,99 ₺, net kâr ~79 ₺) ve transfer baskılı tişört.
- Ürün doğası: **hediye** → satış özel günlere bağlı (Kasım indirimleri, Yılbaşı, 14 Şubat, 8 Mart, Anneler/Babalar Günü).
- Tüm reklam trafiği Trendyol / Hepsiburada ürün sayfalarına gider (kendi web sitesi yok).

## 2. Kapsam

**Sistem otonom yönetir (API ile):**
- Meta Marketing API → Instagram + Facebook (Feed, Stories, Reels, Keşfet, gönderi öne çıkarma)
- Google Ads API → Arama, YouTube, Demand Gen, Görüntülü
- TikTok Marketing API → video reklamlar (Türkiye'de API erişimi teyit edilecek)
- Pinterest Ads API → yalnızca Türkiye'de reklam alımı teyit edilirse

**Sistem yönetmez, kullanıcı elle yönetir:** Trendyol ürün/mağaza/Meta reklamları, HepsiAd.
Sistem bunların harcamasını elle/Excel girişiyle alır, toplam kâr hesabına katar ve zamanlama hatırlatması yapar.

## 3. Ana hedef ve karar kuralları

**Optimizasyon hedefi: ROAS değil, NET KÂR.**

```
satış başı max reklam maliyeti = ürün net kârı (kupa: 79 ₺)
başa baş ROAS                 = satış fiyatı / net kâr   (kupa: ~4,4)
hedef ROAS                    = kullanıcı tanımlı (varsayılan 6)
```

Düşük bütçe stratejisi:
1. **Dağıtma, yoğunlaştır.** Az sayıda kampanya; bütçeyi kanıtlanmış en iyi ürün × kanal kombinasyonuna topla.
2. **Önce sıcak kitle.** Takipçiler, etkileşim kuranlar, video izleyenler → soğuk kitleden ucuz dönüşüm.
3. **Organik kazananı büyüt.** Organikte iyi performans gösteren Instagram gönderilerini öne çıkar (en ucuz yaratıcı içerik).
4. **Zamanlama.** Özel günden 14–21 gün önce bütçeyi kademeli artır, dönem bitince hemen kıs. Dönem dışında minimum bütçe.
5. **Öğrenme fazına saygı.** Bir reklam setini 3–4 gün ve yeterli veri olmadan yargılama; bütçeyi günde en fazla %20–30 değiştir.
6. **Kes ve kaydır.** ROAS < başa baş ve yeterli harcama varsa durdur; bütçeyi kazanana kaydır.
7. **Kreatif testleri.** Her kanalda sürekli 2–3 varyant A/B; kazananı tut, kaybedeni değiştir.

## 4. Sert sınırlar (yapay zekâ ASLA aşamaz — kodla zorunlu)

- Günlük ve aylık toplam bütçe tavanı (tüm kanallar toplamı)
- Tek kampanya için günlük tavan
- Acil durdurma: tek tıkla tüm kanallarda tüm reklamlar durur
- Stok = 0 olan ürüne reklam yok
- Reklam metni yayından önce: yasaklı ifade + platform politikası + marka kuralı kontrolü
- Görsel kuralı: kupada baskı sadece gövdede, kulpa baskı yok — ürünü olduğundan farklı gösteren görsel üretilmez
- Her kararın kaydı (ne, neden, hangi veriye dayanarak) + günlük özet bildirimi

## 5. Toplanacak veri

| Kaynak | Veri |
|---|---|
| Trendyol satıcı API | Ürünler (barkod, başlık, fiyat, stok, görseller), siparişler (`getShipmentPackages` / `getShipmentPackagesStream`), iadeler, sorular |
| Hepsiburada satıcı API | Ürünler, stok, fiyat, siparişler |
| Meta Marketing API | Kampanya/set/reklam yapısı; harcama, gösterim, erişim, tıklama, CTR, CPC, CPM, frekans, video izlenme; yaş/cinsiyet/şehir/yerleşim kırılımları |
| Instagram Graph API | Gönderi etkileşimleri, erişim, takipçi demografisi (öne çıkarılacak gönderiyi seçmek için) |
| Google Ads API | Harcama, gösterim, tıklama, CPC, arama terimleri (negatif kelime için), cihaz/saat/konum kırılımları |
| TikTok / Pinterest API | Harcama, gösterim, tıklama, video izlenme metrikleri |
| Kullanıcı girişi | Ürün maliyeti/net kâr, pazaryeri reklam harcamaları, bütçe tavanları, özel gün takvimi |

**Ölçüm (atribüsyon):** Pazaryerine pixel konulamaz. Satış ↔ reklam eşleştirmesi tahmine dayalıdır:
ürün bazında, zaman penceresinde sipariş artışı ile kanal harcaması karşılaştırılır (artımlı satış / baseline modeli).
Her ürün için kanal bazlı UTM'li link kullanılır. Bu belirsizlik karar motorunda güven aralığı olarak hesaba katılır.

## 6. Teknik mimari — SIFIR maliyet kuralı

**Kural:** Reklam harcaması dışında aylık maliyet = 0 ₺. Ücretli SaaS, ücretli AI API, ücretli hosting yok.
Her bağımlılık açık kaynak (MIT/Apache/LGPL) veya kalıcı ücretsiz katman olmalı.

- **Tür:** Web uygulaması — otonom döngü 7/24 bulutta çalışır.
- **Dil:** C# / **.NET 10** (ASP.NET Core, ücretsiz/açık kaynak). Google Ads'in resmi .NET kütüphanesi var; Meta/TikTok REST ile `HttpClient`.
- **Arayüz:** Blazor Server — panel: kanallar, ürün kârlılığı, karar kaydı, sınır ayarları, acil durdurma.
- **Veritabanı:** PostgreSQL + EF Core (aynı sunucuda, ücretsiz).
- **Zamanlayıcı:** .NET `BackgroundService` / Hangfire (LGPL, ücretsiz sürüm yeterli).
- **Hosting:** Oracle Cloud **Always Free** ARM VM (uygulama + DB tek makinede).
  Yedek plan: GitHub Actions zamanlanmış iş (worker) + Neon/Supabase ücretsiz Postgres.
- **Karar motoru:** Tamamen **deterministik kural motoru** — bütçe, durdurma, büyütme kararları için LLM gerekmez.
- **Kreatif metin:** (1) Şablon + kelime havuzu ile varyasyon üretimi (ücretsiz, offline),
  (2) geliştirme oturumlarında önceden üretilmiş metin kütüphanesi, (3) isteğe bağlı ücretsiz katmanlı LLM API —
  LLM sağlayıcısı arayüz arkasında (`ICopyGenerator`), olmadan da sistem çalışır.
- **Görsel:** Ürün fotoğrafları + SkiaSharp (MIT) ile şablonlu reklam görseli varyasyonları.
- **Bildirim:** Telegram bot (ücretsiz) — günlük özet, alarm, acil durdurma komutu.
- **Gizlilik politikası sayfası** (Meta uygulama incelemesi için): GitHub Pages (ücretsiz).
- **Gizli bilgiler:** API anahtarları asla kodda/repoda değil; ortam değişkeni / user-secrets.
- **Mimari ilke:** Her reklam platformu bir `IAdPlatform` adaptörü (Meta, Google, TikTok, Pinterest). Önce sahte (mock) adaptörle çalışan uçtan uca sistem, sonra gerçek API.

## 7. Otonom döngü

```
TOPLA   → pazaryeri satış/stok + kanal metrikleri
ANALİZ  → ürün × kanal net kâr, tahmini ROAS, trend, özel gün yakınlığı
KARAR   → bütçe kaydır / durdur / büyüt / yeni kampanya / yeni kreatif
SINIR   → sert sınır kontrolü (geçmeyen karar reddedilir ve loglanır)
UYGULA  → platform API'leri
RAPOR   → karar kaydı + günlük özet
```

## 7b. SEO / GEO modülü (organik görünürlük = bedava trafik)

Düşük bütçede en ucuz trafik organiktir. Sistem reklamla birlikte organik görünürlüğü de besler:

- **Anahtar kelime araştırması** (Türkçe arama niyeti: "babaya hediye kupa", "isme özel kupa", "sevgiliye hediye tişört"):
  aynı kelime havuzu hem Google Ads anahtar kelimelerine hem pazaryeri ürün başlıklarına gider.
- **Pazaryeri listeleme optimizasyonu:** Trendyol başlık kuralları (9–13 kelime, marka adı başlıkta yok, aranan kelimeler),
  eksiksiz özellik alanları, açıklamada sık sorulan sorular. Sistem öneri üretir, kullanıcı panelde uygular.
- **Reklam ↔ organik geri besleme:** Google arama terimi raporunda dönüşen kelimeler → ürün başlığı/açıklama önerisi.
- **GEO (yapay zekâ aramalarında görünürlük):** ChatGPT / Gemini / Google AI Overviews "hediye kupa önerisi" gibi sorulara
  EkinHane'nin girebilmesi için marka sinyalleri, yorum/fotoğraflı yorum teşviki ve ileride kendi sitesi için içerik planı.
- Geliştirmede kullanılacak skill'ler: `claude-seo:seo-cluster` (kelime kümeleri), `claude-seo:seo-ecommerce`
  (ürün/pazaryeri görünürlüğü), `claude-seo:seo-geo` (AI arama), `claude-seo:seo-content` (ürün metinleri).

## 8. Yol haritası

1. **Faz 1:** Proje iskeleti, veri modeli, mock adaptörler, kural motoru, sert sınırlar, panel.
2. **Faz 2:** Trendyol + Hepsiburada satıcı API (gerçek satış/stok verisi).
3. **Faz 3:** Meta (Instagram) gerçek entegrasyon — ilk canlı kanal.
4. **Faz 4:** Google Ads, ardından TikTok/Pinterest.
5. **Faz 5:** Yapay zekâ kreatif üretimi + otomatik A/B.

## 9. Kullanıcının paralel yapacakları

- Google Cloud projesi aç → Google Ads API'yi etkinleştir → Basic erişim başvurusu (marka doğrulaması gerekli; Eylül 2026'dan beri erişim seviyesi developer token yerine Cloud projesine bağlı)
- Meta Business doğrulaması + geliştirici uygulaması + `ads_management` / `ads_read` izinleri
- Trendyol (Hesap Bilgilerim > Entegrasyon Bilgileri) ve Hepsiburada (Satıcı Destek > API Entegrasyon) API anahtarları
- Trendyol Partner panelinde Meta (CPAS) reklam uygunluğunu kontrol et
- TikTok ve Pinterest'in Türkiye'de reklam/API erişimini kontrol et
