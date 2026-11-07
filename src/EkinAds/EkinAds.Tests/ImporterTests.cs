using ClosedXML.Excel;
using EkinAds.Core;

namespace EkinAds.Tests;

/// <summary>Excel'ler gerçek pazaryeri dışa aktarım başlıklarıyla, sentetik verilerle üretilir.</summary>
public class ImporterTests
{
    private static MemoryStream Xlsx(string sheet, string[] header, params object?[][] rows)
    {
        using var wb = new XLWorkbook();
        var ws = wb.AddWorksheet(sheet);
        for (int c = 0; c < header.Length; c++) ws.Cell(1, c + 1).Value = header[c];
        for (int r = 0; r < rows.Length; r++)
            for (int c = 0; c < rows[r].Length; c++)
                ws.Cell(r + 2, c + 1).Value = rows[r][c]?.ToString() ?? "";
        var ms = new MemoryStream();
        wb.SaveAs(ms);
        ms.Position = 0;
        return ms;
    }

    private static readonly string[] SettlementHeader =
    [
        "Kayıt No / Fatura No", "Ülke", "İşlem Tipi", "Sipariş No", "Sipariş Tarihi", "İşlem Tarihi", "Satıcı",
        "Satıcı Cari Adı", "Ürün Adı / Açıklama", "Barkod", "Komisyon / Yurt Dışı Stok Destek Oranı", "TY Hakediş",
        "Satıcı Hakediş", "Stopaj", "KDV (%)", "Vade Süresi (İş Günü)", "Teslim Tarihi", "Vade Tarihi", "Toplam Tutar",
    ];

    private static object?[] Sale(string orderNo, string date) =>
        ["1", "Türkiye", "Satış", orderNo, date, date, "Mağaza", "X", "Test Baskılı Porselen Kupa 300 ml", "KP-1",
         "21.0", "73.5", "276.49", "-2.9166", "20.0", "28", date, date, "349.99"];

    private static object?[] Fee(string type, string amount) =>
        ["", "", type, "", "", "", "Mağaza", "X", "açıklama", "", "", "", amount, "", "", "", "", "", ""];

    [Fact]
    public void Trendyol_settlement_two_single_mug_orders_yield_real_contribution()
    {
        using var x = Xlsx("Gelecek Ödeme Detay", SettlementHeader,
            Sale("111", "03.11.2026 10:18"), Sale("222", "03.11.2026 09:36"),
            Fee("Kargo Kesintisi", "-210.98"), Fee("Platform Hizmet Bedeli", "-26.38"));

        var s = Importers.ReadTrendyolSettlement(x, "test.xlsx");
        Assert.Equal(2, s.Lines.Count);
        Assert.Equal(210.98m, s.CargoInclVat);
        Assert.Equal(26.38m, s.ServiceFeeInclVat);
        Assert.Equal(5.83m, s.Stopaj);

        var packages = Summaries.FromTrendyol(s, new BusinessSettings());
        Assert.All(packages, p => Assert.InRange(p.Contribution, 61.37m, 61.39m));

        var month = Summaries.ForMonth(packages, 2026, 11, new BusinessSettings());
        Assert.Equal(2, month.PackageCount);
        Assert.Equal(new DateTime(2026, 11, 3, 10, 18, 0), packages[0].Date);
    }

    [Fact]
    public void Listing_health_flags_license_volume_termin_and_images()
    {
        string[] header = ["Barkod", "Ürün Adı", "Ürün Açıklaması", "Trendyolda Satılacak Fiyat (KDV Dahil)",
            "Komisyon Oranı", "Kategori İsmi", "Görsel 1", "Görsel 2", "Sevkiyat Süresi", "Durum", "Trendyol.com Linki"];
        using var x = Xlsx("Ürünler", header,
            ["A", "Garfield Baskılı Porselen Kupa 300 ml", "", "349.99", "21.0", "Kupa", "g1", "", "1", "", ""],
            ["B", "Yılbaşı Kupası 330 ml", "", "349.99", "21.0", "Kupa", "g1", "g2", "", "", ""],
            ["C", "Eski Ürün", "", "0", "15.5", "Kılıf", "g1", "", "", "Ürün arşivlendi", ""]);

        var products = Importers.ReadTrendyolProducts(x);
        var issues = ListingHealth.Check(products);

        Assert.Contains(issues, i => i.Product.Code == "A" && i.Severity == Severity.Kritik);
        Assert.Contains(issues, i => i.Product.Code == "B" && i.Problem.Contains("330 ml"));
        Assert.Contains(issues, i => i.Product.Code == "B" && i.Problem.Contains("Termin"));
        Assert.DoesNotContain(issues, i => i.Product.Code == "C");
        Assert.False(ListingHealth.IsAdEligible(products[0]));
        Assert.True(ListingHealth.IsAdEligible(products[1]));
    }

    [Fact]
    public void Wrong_file_gives_clear_error()
    {
        using var x = Xlsx("Başka Sayfa", ["a"], ["1"]);
        var ex = Assert.Throws<InvalidDataException>(() => Importers.ReadTrendyolSettlement(x, "f.xlsx"));
        Assert.Contains("Gelecek Ödeme Detay", ex.Message);
    }
}

public class DetectTests
{
    [Theory]
    [InlineData("Gelecek Ödeme Detay", ExcelKind.TrendyolSettlement)]
    [InlineData("Ürünler", ExcelKind.TrendyolProducts)]
    [InlineData("Ürün Bilgisi", ExcelKind.HepsiburadaProducts)]
    public void Detects_file_kind_by_sheet_name(string sheet, ExcelKind expected)
    {
        using var wb = new ClosedXML.Excel.XLWorkbook();
        wb.AddWorksheet(sheet).Cell(1, 1).Value = "x";
        using var ms = new MemoryStream();
        wb.SaveAs(ms);
        ms.Position = 0;
        Assert.Equal(expected, Importers.Detect(ms));
        Assert.Equal(0, ms.Position);
    }
}
