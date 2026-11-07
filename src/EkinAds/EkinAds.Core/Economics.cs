namespace EkinAds.Core;

/// <summary>Bir sipariş satırı: KDV dahil birim satış fiyatı.</summary>
public sealed record OrderLine(ProductCost Product, decimal PriceInclVat, decimal CommissionRate, int Quantity = 1);

/// <summary>Sipariş bazlı kâr dökümü. Tüm tutarlar KDV hariç.</summary>
public sealed record OrderBreakdown(
    decimal GrossInclVat,
    decimal Revenue,
    decimal Commission,
    decimal Cargo,
    bool BaremApplied,
    decimal ServiceFee,
    decimal CollectionFee,
    decimal ProductCost,
    int Units)
{
    public decimal Contribution => Revenue - Commission - Cargo - ServiceFee - CollectionFee - ProductCost;
    public decimal ContributionPerUnit => Units == 0 ? 0 : Contribution / Units;
    /// <summary>Başa baş ROAS: KDV hariç satış / katkı payı. Katkı ≤ 0 ise reklam hiç kârlı olamaz.</summary>
    public decimal? BreakEvenRoas => Contribution <= 0 ? null : Revenue / Contribution;
}

public static class OrderCalculator
{
    public static OrderBreakdown Calculate(
        ChannelRules rules, IReadOnlyList<OrderLine> lines, int desi, BusinessSettings settings)
    {
        if (lines.Count == 0) throw new ArgumentException("Sipariş boş olamaz.", nameof(lines));
        var vat = 1 + settings.VatOnFees;

        decimal gross = 0, revenue = 0, commission = 0, productCost = 0;
        int units = 0;
        foreach (var l in lines)
        {
            var lineGross = l.PriceInclVat * l.Quantity;
            gross += lineGross;
            revenue += lineGross / (1 + l.Product.VatRate);
            var raw = lineGross * l.CommissionRate;
            commission += rules.CommissionRateAppliesToVatInclusiveAmount ? raw / vat : raw;
            productCost += l.Product.UnitCost * l.Quantity;
            units += l.Quantity;
        }
        if (units > 1) productCost += settings.SetOuterBoxCost;

        var barem = rules.BaremUpperLimit is { } limit && gross < limit;
        var cargo = barem ? rules.BaremCargoPrice : rules.Cargo.PriceFor(desi);
        var collection = gross * rules.CollectionFeeRate / vat;

        return new OrderBreakdown(
            R(gross), R(revenue), R(commission), R(cargo), barem,
            R(rules.ServiceFeePerOrder), R(collection), R(productCost), units);
    }

    /// <summary>Tek ürünlü sipariş kısayolu.</summary>
    public static OrderBreakdown Single(
        Channel channel, ProductCost product, decimal priceInclVat, decimal commissionRate, BusinessSettings settings) =>
        Calculate(ChannelRules.For(channel), [new OrderLine(product, priceInclVat, commissionRate)], product.SingleDesi, settings);

    /// <summary>Bir satış için harcanabilecek en yüksek reklam tutarı (korunacak katkı düşülmüş).</summary>
    public static decimal MaxAdSpendPerOrder(OrderBreakdown b, BusinessSettings settings) =>
        Math.Max(0, b.Contribution - settings.ProtectedContributionPerOrder);

    /// <summary>Fiyat artışında aynı toplam kârı korumak için satış adedinin düşebileceği en yüksek oran.</summary>
    public static decimal MaxVolumeDropToBreakEven(OrderBreakdown current, OrderBreakdown candidate) =>
        candidate.Contribution <= 0 ? 0 : Math.Max(0, 1 - current.Contribution / candidate.Contribution);

    private static decimal R(decimal v) => Math.Round(v, 2, MidpointRounding.AwayFromZero);
}
