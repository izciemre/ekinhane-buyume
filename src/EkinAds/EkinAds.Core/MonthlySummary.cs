namespace EkinAds.Core;

public sealed record PackageResult(string OrderNo, DateTime Date, Channel Channel, int Units, decimal GrossInclVat, decimal Contribution,
    IReadOnlyList<string>? Codes = null);

/// <summary>"Gerçekleşen" ay özeti: hakediş verisinden, tahmin değil.</summary>
public sealed record MonthlySummary(
    int Year, int Month, IReadOnlyList<PackageResult> Packages, decimal Contribution,
    decimal FixedCash, decimal FixedTotal, int Target)
{
    public int PackageCount => Packages.Count;
    public decimal Gross => Packages.Sum(p => p.GrossInclVat);
    public decimal AvgContribution => PackageCount == 0 ? 0 : Contribution / PackageCount;
    public decimal NetCash => Contribution - FixedCash;
    public decimal NetAfterAmortisation => Contribution - FixedTotal;
    public double TargetProgress => Target == 0 ? 0 : Math.Min(1, (double)PackageCount / Target);
    /// <summary>Sabit nakit gideri karşılamak için gereken paket; ortalama katkı yoksa null.</summary>
    public int? BreakEvenPackages => AvgContribution <= 0 ? null : (int)Math.Ceiling(FixedCash / AvgContribution);
}

public static class Summaries
{
    /// <summary>
    /// Trendyol hakedişlerini siparişlere çevirir. Kargo ve hizmet bedeli hakedişte toplu geldiği için
    /// siparişlere eşit dağıtılır; ürün maliyeti ürün adından tahmin edilir.
    /// </summary>
    public static List<PackageResult> FromTrendyol(TrendyolSettlement s, BusinessSettings settings)
    {
        var vat = 1 + settings.VatOnFees;
        var orders = s.Lines.GroupBy(l => l.OrderNo).ToList();
        if (orders.Count == 0) return [];
        var cargoPer = s.CargoInclVat / vat / orders.Count;
        var servicePer = s.ServiceFeeInclVat / vat / orders.Count;

        return orders.Select(g =>
        {
            decimal revenue = 0, commission = 0, cost = 0;
            foreach (var l in g)
            {
                revenue += l.GrossInclVat / (1 + l.VatRate);
                commission += l.GrossInclVat * l.CommissionRate / vat;
                cost += GuessProduct(l.ProductName, settings).UnitCost;
            }
            if (g.Count() > 1) cost += settings.SetOuterBoxCost;
            var contribution = revenue - commission - cargoPer - servicePer - cost;
            return new PackageResult(g.Key, g.First().OrderDate, Channel.Trendyol, g.Count(),
                g.Sum(l => l.GrossInclVat), Math.Round(contribution, 2), g.Select(l => l.Barcode).ToList());
        }).ToList();
    }

    /// <summary>
    /// Hepsiburada hakedişini siparişlere çevirir. Kesintiler satır satır gerçek tutarlardır (KDV dahil).
    /// Hakedişte adet yazmadığı için adet, satır tutarı / ürünün olağan fiyatından tahmin edilir.
    /// Stopaj gider sayılmaz (gelir vergisine mahsup edilen ön ödeme).
    /// </summary>
    public static List<PackageResult> FromHepsiburada(IEnumerable<HepsiburadaSettlementRow> rows, BusinessSettings settings)
    {
        var vat = 1 + settings.VatOnFees;
        return rows.GroupBy(r => r.OrderNo).Select(g =>
        {
            var sales = g.Where(r => r.Type == "Sipariş tutarı").ToList();
            decimal gross = 0, revenue = 0, cost = 0;
            int units = 0;
            var codes = new List<string>();
            foreach (var line in sales)
            {
                var product = GuessProduct(line.ProductName, settings);
                var qty = product.TypicalPrice > 0 ? Math.Max(1, (int)Math.Round(line.AmountInclVat / product.TypicalPrice)) : 1;
                gross += line.AmountInclVat;
                revenue += line.AmountInclVat / (1 + product.VatRate);
                cost += product.UnitCost * qty;
                units += qty;
                codes.AddRange(Enumerable.Repeat(line.Sku, qty));
            }
            if (units > 1) cost += settings.SetOuterBoxCost;
            var fees = g.Where(r => r.Type != "Sipariş tutarı" && !r.Type.Contains("Stopaj", StringComparison.OrdinalIgnoreCase))
                        .Sum(r => -r.AmountInclVat) / vat;
            var date = sales.Count > 0 ? sales.Min(r => r.Date) : g.Min(r => r.Date);
            return new PackageResult(g.Key, date, Channel.Hepsiburada, units, gross, Math.Round(revenue - fees - cost, 2), codes);
        }).Where(p => p.Units > 0).ToList();
    }

    public static MonthlySummary ForMonth(IEnumerable<PackageResult> all, int year, int month, BusinessSettings s)
    {
        var list = all.Where(p => p.Date.Year == year && p.Date.Month == month)
                      .DistinctBy(p => (p.Channel, p.OrderNo)).OrderBy(p => p.Date).ToList();
        return new MonthlySummary(year, month, list, list.Sum(p => p.Contribution),
            s.MonthlyFixedCash, s.MonthlyFixedTotal, s.MonthlyPackageTarget);
    }

    public static ProductCost GuessProduct(string name, BusinessSettings s)
    {
        var n = name.ToLowerInvariant();
        if (n.Contains("tişört") || n.Contains("t-shirt")) return s.Product("Regular tişört");
        if (n.Contains("cam kupa")) return s.Product("Cam kupa");
        return s.Product("Porselen kupa");
    }
}
