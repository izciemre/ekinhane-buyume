using System.Globalization;
using ClosedXML.Excel;

namespace EkinAds.Core;

public sealed record SettlementLine(
    string OrderNo, DateTime OrderDate, string ProductName, string Barcode,
    decimal CommissionRate, decimal GrossInclVat, decimal VatRate);

/// <summary>Trendyol "Gelecek Tahmini Ödemelerim" Excel'i. Kesinti tutarları KDV dahil, satıcı hakedişinden düşülen haliyle.</summary>
public sealed record TrendyolSettlement(
    IReadOnlyList<SettlementLine> Lines, decimal CargoInclVat, decimal ServiceFeeInclVat, decimal Stopaj, string SourceFile);

public sealed record HepsiburadaSettlementRow(
    string OrderNo, DateTime Date, string Type, string Sku, string ProductName, decimal AmountInclVat);

public sealed record MarketplaceProduct(
    Channel Channel, string Code, string Name, string Description, decimal PriceInclVat,
    decimal CommissionRate, string Category, int ImageCount, string ShippingDays, bool Archived, string Link);

public enum ExcelKind { TrendyolSettlement, TrendyolProducts, HepsiburadaProducts, HepsiburadaSettlement }

public static class Importers
{
    /// <summary>Dosyanın hangi pazaryeri dışa aktarımı olduğunu sayfa adından anlar.</summary>
    public static ExcelKind Detect(Stream xlsx)
    {
        HashSet<string> names;
        HashSet<string> firstHeader;
        try
        {
            using var wb = new XLWorkbook(xlsx);
            names = wb.Worksheets.Select(w => w.Name).ToHashSet();
            firstHeader = wb.Worksheets.First().FirstRowUsed()?.Cells().Select(c => c.GetString().Trim()).ToHashSet() ?? [];
        }
        catch (Exception ex) when (ex is not InvalidDataException)
        {
            throw new InvalidDataException("Bu dosya bir Excel (.xlsx) dosyası değil veya açılamıyor.", ex);
        }
        if (xlsx.CanSeek) xlsx.Position = 0;
        if (names.Contains("Gelecek Ödeme Detay")) return ExcelKind.TrendyolSettlement;
        if (names.Contains("Ürünler")) return ExcelKind.TrendyolProducts;
        if (names.Contains("Ürün Bilgisi")) return ExcelKind.HepsiburadaProducts;
        if (firstHeader.Contains("Kayıt Tipi") && firstHeader.Contains("Sipariş No") && firstHeader.Contains("Toplam Tutar (KDV Dahil)"))
            return ExcelKind.HepsiburadaSettlement;
        throw new InvalidDataException(
            "Bu Excel tanınmadı. Trendyol 'Gelecek Tahmini Ödemelerim', Hepsiburada hakediş 'Detayları indir', Trendyol ürün listesi veya Hepsiburada ürün bilgisi dosyası yükleyin.");
    }

    private static readonly CultureInfo Tr = CultureInfo.GetCultureInfo("tr-TR");

    public static TrendyolSettlement ReadTrendyolSettlement(Stream xlsx, string fileName)
    {
        var rows = ReadRows(xlsx, "Gelecek Ödeme Detay");
        var lines = new List<SettlementLine>();
        decimal cargo = 0, service = 0, stopaj = 0;
        foreach (var r in rows)
        {
            var type = Get(r, "İşlem Tipi");
            var desc = Get(r, "Ürün Adı / Açıklama");
            var sellerNet = Dec(Get(r, "Satıcı Hakediş"));
            if (type == "Satış")
            {
                lines.Add(new SettlementLine(
                    Get(r, "Sipariş No"), Date(Get(r, "Sipariş Tarihi")), desc, Get(r, "Barkod"),
                    Dec(Get(r, "Komisyon / Yurt Dışı Stok Destek Oranı")) / 100m,
                    Dec(Get(r, "Toplam Tutar")), Dec(Get(r, "KDV (%)")) / 100m));
                stopaj += -Dec(Get(r, "Stopaj"));
            }
            else if (type == "Kargo Kesintisi") cargo += -sellerNet;
            else if (type == "Platform Hizmet Bedeli") service += -sellerNet;
            else if (desc.Contains("Stopaj", StringComparison.OrdinalIgnoreCase) && lines.Count > 0 && stopaj == 0) stopaj += -sellerNet;
        }
        return new TrendyolSettlement(lines, cargo, service, Math.Round(stopaj, 2), fileName);
    }

    /// <summary>Hepsiburada "Gelecek tahmini ödemeler → Detayları indir" Excel'i. Her kesinti sipariş + ürün bazında, KDV dahil.</summary>
    public static List<HepsiburadaSettlementRow> ReadHepsiburadaSettlement(Stream xlsx) =>
        ReadRows(xlsx, sheet: null)
            .Where(r => Get(r, "Kayıt Tipi").Length > 0 && Get(r, "Sipariş No").Length > 0)
            .Select(r => new HepsiburadaSettlementRow(
                Get(r, "Sipariş No"), Date(Get(r, "Kayıt Tarihi")), Get(r, "Kayıt Tipi"),
                Get(r, "Ürün No (SKU)"), Get(r, "Ürün Adı"), Dec(Get(r, "Toplam Tutar (KDV Dahil)"))))
            .ToList();

    public static List<MarketplaceProduct> ReadTrendyolProducts(Stream xlsx) =>
        ReadRows(xlsx, "Ürünler").Select(r => new MarketplaceProduct(
            Channel.Trendyol, Get(r, "Barkod"), Get(r, "Ürün Adı"), Get(r, "Ürün Açıklaması"),
            Dec(Get(r, "Trendyolda Satılacak Fiyat (KDV Dahil)")), Dec(Get(r, "Komisyon Oranı")) / 100m,
            Get(r, "Kategori İsmi"), CountImages(r, 8), Get(r, "Sevkiyat Süresi"),
            Get(r, "Durum") == "Ürün arşivlendi", Get(r, "Trendyol.com Linki"))).ToList();

    public static List<MarketplaceProduct> ReadHepsiburadaProducts(Stream xlsx) =>
        ReadRows(xlsx, "Ürün Bilgisi").Select(r => new MarketplaceProduct(
            Channel.Hepsiburada, Get(r, "HB Ürün Kodu (SKU)"), Get(r, "Ürün Adı"), Get(r, "Ürün Açıklaması"),
            0m, 0.09m, "", CountImages(r, 10), "", false, "")).ToList();

    // ---- helpers ----

    private static List<Dictionary<string, string>> ReadRows(Stream xlsx, string? sheet)
    {
        using var wb = new XLWorkbook(xlsx);
        var ws = sheet is null ? wb.Worksheets.First() : wb.Worksheets.FirstOrDefault(w => w.Name == sheet)
                 ?? throw new InvalidDataException($"Excel'de '{sheet}' sayfası bulunamadı. Doğru dosyayı mı yüklediniz?");
        var used = ws.RangeUsed();
        if (used is null) return [];
        var header = used.FirstRow().Cells().Select(c => c.GetString().Trim()).ToList();
        var result = new List<Dictionary<string, string>>();
        foreach (var row in used.RowsUsed().Skip(1))
        {
            var d = new Dictionary<string, string>();
            for (int i = 0; i < header.Count; i++)
                if (header[i].Length > 0) d[header[i]] = row.Cell(i + 1).GetFormattedString().Trim();
            if (d.Values.Any(v => v.Length > 0)) result.Add(d);
        }
        return result;
    }

    private static string Get(Dictionary<string, string> r, string key) => r.TryGetValue(key, out var v) ? v : "";

    private static int CountImages(Dictionary<string, string> r, int max) =>
        Enumerable.Range(1, max).Count(i => Get(r, $"Görsel {i}").Length > 0);

    internal static decimal Dec(string s)
    {
        if (string.IsNullOrWhiteSpace(s)) return 0;
        s = s.Replace("₺", "").Replace("TL", "").Trim();
        // "1.179,97" (tr) veya "349.99" (invariant)
        if (s.Contains(',') ) return decimal.Parse(s, NumberStyles.Any, Tr);
        return decimal.Parse(s, NumberStyles.Any, CultureInfo.InvariantCulture);
    }

    private static DateTime Date(string s) =>
        DateTime.TryParseExact(s, ["dd.MM.yyyy HH:mm", "dd.MM.yyyy", "yyyy-MM-dd", "yyyy-MM-dd HH:mm:ss"], Tr, DateTimeStyles.None, out var d) ? d
        : DateTime.TryParse(s, Tr, DateTimeStyles.None, out d) ? d : DateTime.MinValue;
}
