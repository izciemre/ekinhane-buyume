namespace EkinAds.Core;

public enum TestGroup { A, B }

/// <summary>Testteki bir ürün. Müşterinin gördüğü fiyat (kampanya vb.) satış fiyatından farklı olabilir.</summary>
public sealed record PriceTestItem(string Code, string Name, TestGroup Group, decimal ListPrice, decimal? CustomerPrice = null)
{
    public decimal SeenPrice => CustomerPrice ?? ListPrice;
}

public sealed record PriceTest(
    string Name, Channel Channel, DateTime Start, DateTime? End,
    decimal PriceA, decimal PriceB, List<PriceTestItem> Items)
{
    public decimal ExpectedPrice(TestGroup g) => g == TestGroup.A ? PriceA : PriceB;

    /// <summary>Müşterinin gördüğü fiyat grubun test fiyatı değilse ürün sonucu bozar ve dışarıda bırakılır.</summary>
    public bool IsValid(PriceTestItem i) => i.SeenPrice == ExpectedPrice(i.Group);
}

public sealed record PriceTestGroupResult(TestGroup Group, decimal Price, int Products, int Orders, int Units, decimal Contribution)
{
    public decimal UnitsPerProduct => Products == 0 ? 0 : (decimal)Units / Products;
    public decimal ContributionPerProduct => Products == 0 ? 0 : Contribution / Products;
}

public sealed record PriceTestResult(
    PriceTestGroupResult A, PriceTestGroupResult B, int ExcludedProducts, int MinOrders, int Days)
{
    public int TotalOrders => A.Orders + B.Orders;
    public bool EnoughData => TotalOrders >= MinOrders && A.Products > 0 && B.Products > 0;

    /// <summary>Ürün başına kâra göre kazanan grup; veri yetersizse null.</summary>
    public TestGroup? Winner => !EnoughData ? null
        : A.ContributionPerProduct >= B.ContributionPerProduct ? TestGroup.A : TestGroup.B;

    /// <summary>A'nın (yüksek fiyat) satış adedindeki değişim, B'ye göre (ürün başına).</summary>
    public decimal? VolumeChangeA => B.UnitsPerProduct == 0 ? null : A.UnitsPerProduct / B.UnitsPerProduct - 1;
}

public static class PriceTests
{
    public const int DefaultMinOrders = 20;

    /// <summary>Mevcut ürün listesinden test kurar: A fiyatındakiler A, B fiyatındakiler B grubu (sadece reklama uygun, aktif ürünler).</summary>
    public static PriceTest Create(string name, Channel channel, DateTime start, decimal priceA, decimal priceB,
        IEnumerable<MarketplaceProduct> products) =>
        new(name, channel, start.Date, null, priceA, priceB,
            products.Where(p => p.Channel == channel && ListingHealth.IsAdEligible(p))
                    .Where(p => p.PriceInclVat == priceA || p.PriceInclVat == priceB)
                    .Select(p => new PriceTestItem(p.Code, p.Name, p.PriceInclVat == priceA ? TestGroup.A : TestGroup.B, p.PriceInclVat))
                    .OrderBy(i => i.Group).ThenBy(i => i.Name).ToList());

    public static PriceTestResult Evaluate(PriceTest test, IEnumerable<PackageResult> packages, DateTime today,
        int minOrders = DefaultMinOrders)
    {
        var end = test.End ?? today;
        var valid = test.Items.Where(test.IsValid).ToDictionary(i => i.Code);
        var stats = new Dictionary<TestGroup, (HashSet<string> orders, int units, decimal contribution)>
        {
            [TestGroup.A] = ([], 0, 0m),
            [TestGroup.B] = ([], 0, 0m),
        };

        foreach (var p in packages.Where(p => p.Channel == test.Channel && p.Date.Date >= test.Start && p.Date.Date <= end.Date))
        {
            var codes = p.Codes ?? [];
            if (codes.Count == 0) continue;
            var share = p.Contribution / codes.Count; // çok ürünlü siparişte kâr ürünlere eşit bölünür
            foreach (var code in codes)
            {
                if (!valid.TryGetValue(code, out var item)) continue;
                var s = stats[item.Group];
                s.orders.Add(p.OrderNo);
                stats[item.Group] = (s.orders, s.units + 1, s.contribution + share);
            }
        }

        PriceTestGroupResult R(TestGroup g) => new(g, test.ExpectedPrice(g),
            valid.Values.Count(i => i.Group == g), stats[g].orders.Count, stats[g].units, Math.Round(stats[g].contribution, 2));

        return new PriceTestResult(R(TestGroup.A), R(TestGroup.B),
            test.Items.Count - valid.Count, minOrders, Math.Max(0, (end.Date - test.Start).Days + 1));
    }
}
