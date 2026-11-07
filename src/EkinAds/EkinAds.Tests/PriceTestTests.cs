using EkinAds.Core;

namespace EkinAds.Tests;

public class PriceTestTests
{
    private static MarketplaceProduct P(string code, string name, decimal price) =>
        new(Channel.Trendyol, code, name, "", price, 0.21m, "Kupa", 4, "1", false, "");

    private static readonly DateTime Start = new(2026, 11, 8);

    private static PriceTest NewTest() => PriceTests.Create("Kupa 389,99", Channel.Trendyol, Start, 389.99m, 349.99m,
    [
        P("A1", "Sözlü Kupa 300 ml", 389.99m), P("A2", "Komik Kupa 300 ml", 389.99m),
        P("B1", "Yılbaşı Kupası 300 ml", 349.99m), P("B2", "Anne Kupası 300 ml", 349.99m),
        P("X", "Garfield Baskılı Kupa", 349.99m),          // lisans riski → teste girmez
        P("O", "İsme Özel Öğretmen Kupası", 379.99m),     // test fiyatında değil → girmez
    ]);

    private static PackageResult Pkg(string no, int day, decimal contribution, params string[] codes) =>
        new(no, Start.AddDays(day), Channel.Trendyol, codes.Length, 0, contribution, codes);

    [Fact]
    public void Create_groups_by_price_and_skips_ineligible_products()
    {
        var t = NewTest();
        Assert.Equal(["A1", "A2"], t.Items.Where(i => i.Group == TestGroup.A).Select(i => i.Code).Order());
        Assert.Equal(["B1", "B2"], t.Items.Where(i => i.Group == TestGroup.B).Select(i => i.Code).Order());
        Assert.DoesNotContain(t.Items, i => i.Code is "X" or "O");
    }

    [Fact]
    public void Product_whose_customer_sees_campaign_price_is_excluded()
    {
        var t = NewTest();
        var a1 = t.Items.Single(i => i.Code == "A1");
        t.Items[t.Items.IndexOf(a1)] = a1 with { CustomerPrice = 349.99m };

        var r = PriceTests.Evaluate(t, [Pkg("1", 1, 77.63m, "A1"), Pkg("2", 1, 77.63m, "A2")], Start.AddDays(7), minOrders: 1);

        Assert.Equal(1, r.ExcludedProducts);
        Assert.Equal(1, r.A.Products);
        Assert.Equal(1, r.A.Orders); // A1 siparişi sayılmaz
    }

    [Fact]
    public void Not_enough_data_gives_no_winner()
    {
        var r = PriceTests.Evaluate(NewTest(), [Pkg("1", 1, 77.63m, "A1")], Start.AddDays(3));
        Assert.False(r.EnoughData);
        Assert.Null(r.Winner);
    }

    [Fact]
    public void Higher_price_wins_when_profit_per_product_is_higher_despite_fewer_sales()
    {
        // A: 9 satış × 77,63 · B: 11 satış × 61,38 (A'da satış %18 düşük ama kâr yüksek)
        var pk = new List<PackageResult>();
        for (int i = 0; i < 9; i++) pk.Add(Pkg($"a{i}", i % 7, 77.63m, i % 2 == 0 ? "A1" : "A2"));
        for (int i = 0; i < 11; i++) pk.Add(Pkg($"b{i}", i % 7, 61.38m, i % 2 == 0 ? "B1" : "B2"));
        pk.Add(Pkg("before", -1, 61.38m, "B1")); // test başlamadan önce → sayılmaz

        var r = PriceTests.Evaluate(NewTest(), pk, Start.AddDays(20));

        Assert.True(r.EnoughData);
        Assert.Equal(20, r.TotalOrders);
        Assert.Equal(TestGroup.A, r.Winner);
        Assert.InRange(r.VolumeChangeA!.Value, -0.19m, -0.18m);
    }

    [Fact]
    public void Multi_item_order_splits_profit_between_products()
    {
        var r = PriceTests.Evaluate(NewTest(), [Pkg("1", 1, 100m, "A1", "B1")], Start.AddDays(2), minOrders: 1);
        Assert.Equal(50m, r.A.Contribution);
        Assert.Equal(50m, r.B.Contribution);
    }
}
