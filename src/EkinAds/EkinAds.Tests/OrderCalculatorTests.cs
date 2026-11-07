using EkinAds.Core;

namespace EkinAds.Tests;

/// <summary>Beklenen değerler gerçek faturalar, hakediş raporları ve docs/MALIYET.md'den.</summary>
public class OrderCalculatorTests
{
    private static readonly BusinessSettings S = new();
    private static ProductCost Kupa => S.Product("Porselen kupa");

    [Fact]
    public void Trendyol_single_mug_349_matches_real_settlement()
    {
        var b = OrderCalculator.Single(Channel.Trendyol, Kupa, 349.99m, 0.21m, S);

        Assert.Equal(291.66m, b.Revenue);
        Assert.Equal(61.25m, b.Commission);   // hakedişte 73,50 KDV dahil
        Assert.True(b.BaremApplied);
        Assert.Equal(87.91m, b.Cargo);        // hakedişte 105,49 KDV dahil
        Assert.Equal(10.99m, b.ServiceFee);
        Assert.Equal(61.38m, b.Contribution);
    }

    [Fact]
    public void Trendyol_389_crosses_barem_and_uses_dhl_desi_price()
    {
        var b = OrderCalculator.Single(Channel.Trendyol, Kupa, 389.99m, 0.21m, S);

        Assert.False(b.BaremApplied);
        Assert.Equal(97.99m, b.Cargo);
        Assert.Equal(77.63m, b.Contribution);
    }

    [Fact]
    public void Trendyol_price_test_volume_threshold_is_about_21_percent()
    {
        var now = OrderCalculator.Single(Channel.Trendyol, Kupa, 349.99m, 0.21m, S);
        var test = OrderCalculator.Single(Channel.Trendyol, Kupa, 389.99m, 0.21m, S);

        Assert.InRange(OrderCalculator.MaxVolumeDropToBreakEven(now, test), 0.20m, 0.22m);
    }

    [Fact]
    public void Hepsiburada_single_mug_349()
    {
        var b = OrderCalculator.Single(Channel.Hepsiburada, Kupa, 349.99m, 0.09m, S);

        Assert.Equal(31.50m, b.Commission);   // panelde "Tutar: 31.50 TL"
        Assert.Equal(97.99m, b.Cargo);
        Assert.Equal(78.72m, b.Contribution);
    }

    [Fact]
    public void Hepsiburada_real_three_mug_order_matches_settlement_fees()
    {
        var cam = S.Product("Cam kupa");
        var b = OrderCalculator.Calculate(ChannelRules.HepsiburadaDhl,
            [new(Kupa, 349.99m, 0.09m), new(cam, 414.99m, 0.09m, 2)], desi: 5, S);

        Assert.Equal(1179.97m, b.GrossInclVat);
        Assert.Equal(106.20m, b.Commission);  // 127,44 KDV dahil
        Assert.Equal(137.99m, b.Cargo);       // 165,59 KDV dahil = DHL 5 desi
        Assert.Equal(7.87m, b.CollectionFee); // 9,44 KDV dahil
        Assert.Equal(3, b.Units);
    }

    [Theory]
    [InlineData(2, 629.99, 3, 147.50)]
    [InlineData(3, 899.99, 5, 228.12)]
    public void Trendyol_mug_sets(int qty, double price, int desi, double expected)
    {
        var b = OrderCalculator.Calculate(ChannelRules.TrendyolDhl,
            [new(Kupa, (decimal)price / qty, 0.21m, qty)], desi, S);

        Assert.Equal((decimal)expected, b.Contribution);
    }

    [Fact]
    public void Tshirt_uses_10_percent_product_vat_but_20_percent_fee_vat()
    {
        var b = OrderCalculator.Single(Channel.Trendyol, S.Product("Regular tişört"), 599.99m, 0.215m, S);

        Assert.Equal(545.45m, b.Revenue);
        Assert.Equal(107.50m, b.Commission);
        Assert.Equal(97.99m, b.Cargo);
        Assert.Equal(180.76m, b.Contribution);
    }

    [Fact]
    public void Default_protected_contribution_is_20()
    {
        var b = OrderCalculator.Single(Channel.Trendyol, Kupa, 349.99m, 0.21m, S);
        Assert.Equal(41.38m, OrderCalculator.MaxAdSpendPerOrder(b, S));
    }

    [Fact]
    public void Max_ad_spend_respects_protected_contribution()
    {
        var s = S with { ProtectedContributionPerOrder = 30m };
        var b = OrderCalculator.Single(Channel.Trendyol, Kupa, 349.99m, 0.21m, s);

        Assert.Equal(31.38m, OrderCalculator.MaxAdSpendPerOrder(b, s));
    }

    [Fact]
    public void Fixed_costs_cash_excludes_amortisation()
    {
        Assert.Equal(1507.38m, S.MonthlyFixedTotal - S.MonthlyFixedCash);
    }
}
