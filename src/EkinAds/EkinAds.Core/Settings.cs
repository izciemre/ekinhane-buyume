namespace EkinAds.Core;

public enum Channel { Trendyol, Hepsiburada }

/// <summary>Kargo firmasının desi bazlı fiyat tablosu (KDV hariç).</summary>
public sealed record CargoTariff(string Carrier, IReadOnlyList<decimal> PriceByDesi)
{
    /// <summary>0..n desi için fiyat; tablo dışındaysa son değer.</summary>
    public decimal PriceFor(int desi)
    {
        if (desi < 0) desi = 0;
        return desi < PriceByDesi.Count ? PriceByDesi[desi] : PriceByDesi[^1];
    }

    /// <summary>Trendyol anlaşmalı kargo listesi, 13 Temmuz 2026, DHL eCommerce, 0–10 desi.</summary>
    public static CargoTariff DhlEcommerce { get; } = new("DHL eCommerce",
        [97.99m, 97.99m, 97.99m, 110.99m, 124.99m, 137.99m, 150.99m, 159.99m, 169.99m, 179.99m, 189.99m]);
}

public sealed record ChannelRules
{
    public required Channel Channel { get; init; }
    /// <summary>Komisyon tutarı KDV dahil mi kesiliyor (Trendyol) yoksa KDV hariç oran mı (Hepsiburada)?</summary>
    public required bool CommissionRateAppliesToVatInclusiveAmount { get; init; }
    /// <summary>Sipariş başına platform hizmet bedeli, KDV hariç.</summary>
    public decimal ServiceFeePerOrder { get; init; } = 10.99m;
    /// <summary>Satış tutarının yüzdesi olarak tahsilat bedeli (KDV dahil kesilir). Trendyol: 0.</summary>
    public decimal CollectionFeeRate { get; init; }
    /// <summary>Bu tutarın altındaki siparişlerde barem kargo uygulanır (KDV dahil sipariş tutarı). Null = barem yok.</summary>
    public decimal? BaremUpperLimit { get; init; }
    /// <summary>Barem kargo fiyatı, KDV hariç.</summary>
    public decimal BaremCargoPrice { get; init; }
    public required CargoTariff Cargo { get; init; }

    public static ChannelRules TrendyolDhl { get; } = new()
    {
        Channel = Channel.Trendyol,
        CommissionRateAppliesToVatInclusiveAmount = true,
        BaremUpperLimit = 350m,
        BaremCargoPrice = 87.91m, // 3 Kasım 2026 hakedişinde gerçekleşen (105,49 KDV dahil)
        Cargo = CargoTariff.DhlEcommerce,
    };

    public static ChannelRules HepsiburadaDhl { get; } = new()
    {
        Channel = Channel.Hepsiburada,
        CommissionRateAppliesToVatInclusiveAmount = false,
        CollectionFeeRate = 0.008m,
        Cargo = CargoTariff.DhlEcommerce,
    };

    public static ChannelRules For(Channel c) => c == Channel.Trendyol ? TrendyolDhl : HepsiburadaDhl;
}

/// <summary>Ürün tipinin birim maliyeti (KDV hariç, kargo hariç).</summary>
/// <param name="TypicalPrice">Olağan KDV dahil satış fiyatı; hakedişte adet yazmadığında adedi tahmin etmek için.</param>
public sealed record ProductCost(string Name, decimal UnitCost, decimal VatRate, int SingleDesi, decimal TypicalPrice = 0);

public sealed record FixedCost(string Name, decimal Monthly, bool IsCash = true);

public sealed record BusinessSettings
{
    public decimal VatOnFees { get; init; } = 0.20m;
    public decimal SetOuterBoxCost { get; init; } = 5.00m;
    public int MonthlyPackageTarget { get; init; } = 80;
    /// <summary>Her siparişte korunmak istenen asgari katkı (reklam tavanını belirler).</summary>
    public decimal ProtectedContributionPerOrder { get; init; } = 20m;

    public List<ProductCost> Products { get; init; } =
    [
        // kupa 52,30 + korunaklı kutu 10,85 + kâğıt 0,90 + mürekkep ~2 + bant 0,30 + etiket ~1 + fire %5 ~2,78
        new("Porselen kupa", 70.13m, 0.20m, 2, 349.99m),
        // cam kupa 69,69 + kutu 6,22 + kâğıt/mürekkep/bant ~3,20 + fire ~3,64 (+ korunaklı kutu ayrıca)
        new("Cam kupa", 93.60m, 0.20m, 2, 414.99m),
        // regular tişört 118 + kâğıt 2,71 + mürekkep ~3 + bant 0,30 + poşet/etiket ~3 + fire ~6,20 + iade payı ~15
        new("Regular tişört", 148.21m, 0.10m, 2, 599.99m),
    ];

    public List<FixedCost> FixedCosts { get; init; } =
    [
        new("Muhasebeci", 3600m),
        new("Muhtasar stopajı (muhasebeci makbuzu, teyit edilecek)", 480m),
        new("KDV beyannamesi damga vergisi", 791m),
        new("Muhtasar damga vergisi (3 ayda 939,70)", 313.23m),
        new("Geçici vergi damga (3 ayda 1.085,20)", 361.73m),
        new("Baskı seti amortismanı (36.177 / 24 ay)", 1507.38m, IsCash: false),
    ];

    public decimal MonthlyFixedTotal => FixedCosts.Sum(f => f.Monthly);
    public decimal MonthlyFixedCash => FixedCosts.Where(f => f.IsCash).Sum(f => f.Monthly);

    public ProductCost Product(string name) =>
        Products.FirstOrDefault(p => p.Name == name) ?? throw new KeyNotFoundException(name);
}
