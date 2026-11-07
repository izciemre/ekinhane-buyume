namespace EkinAds.Core;

public enum Severity { Kritik, Uyari, Bilgi }

public sealed record ListingIssue(MarketplaceProduct Product, Severity Severity, string Problem, string Fix);

/// <summary>Pazaryeri ürün listelerinde satış ve reklamı engelleyen sorunları bulur.</summary>
public static class ListingHealth
{
    /// <summary>Tescilli marka / lisanslı karakter içerdiği için pazaryeri kaldırma ve reklam reddi riski taşıyan ifadeler.</summary>
    public static readonly string[] LicenseRiskTerms =
    [
        "barbie", "powerpuff", "garfield", "hello kitty", "kuromi", "şirinler", "marvel", "the fairly",
        "harry styles", "ac dc", "ac/dc", "rolling stones", "nirvana", "porsche", "patronum", "this is fine",
        "disney", "pokemon", "sanrio", "nike", "adidas", "ferrari", "bmw", "mercedes",
    ];

    /// <summary>Meta/Google'da özel reklam kategorisi (siyasi/sosyal konu) gerektiren ifadeler.</summary>
    public static readonly string[] SocialIssueTerms = ["palestine", "filistin", "seçim", "parti"];

    public const string MugVolume = "300 ml";

    public static List<ListingIssue> Check(IEnumerable<MarketplaceProduct> products)
    {
        var issues = new List<ListingIssue>();
        foreach (var p in products.Where(p => !p.Archived))
        {
            var name = p.Name.ToLowerInvariant();
            if (LicenseRiskTerms.FirstOrDefault(name.Contains) is { } term)
                issues.Add(new(p, Severity.Kritik, $"Lisans/marka riski: \"{term}\"",
                    "Satışa kapat veya özgün tasarımla değiştir. Reklam verilmez."));

            if (SocialIssueTerms.FirstOrDefault(name.Contains) is { } social)
                issues.Add(new(p, Severity.Bilgi, $"Siyasi/sosyal içerik: \"{social}\"",
                    "Satılabilir; reklam için platformun özel kategori yetkilendirmesi gerekir."));

            if (p.Name.Contains("330 ml"))
                issues.Add(new(p, Severity.Uyari, "Başlıkta 330 ml yazıyor", $"Başlığı {MugVolume} olarak düzelt."));
            else if (p.Description.Contains("330 ml"))
                issues.Add(new(p, Severity.Uyari, "Açıklamada 330 ml geçiyor", $"Açıklamayı {MugVolume} olarak düzelt."));

            if (p.Channel == Channel.Trendyol && string.IsNullOrWhiteSpace(p.ShippingDays))
                issues.Add(new(p, Severity.Uyari, "Termin süresi boş", "Panelde termin süresini 1 gün yap (barem kargo için)."));

            if (p.ImageCount <= 1)
                issues.Add(new(p, Severity.Uyari, $"{p.ImageCount} görsel", "En az 4 görsel ekle: kapak, açı, baskı detayı, kullanım."));
            else if (p.ImageCount < 4)
                issues.Add(new(p, Severity.Bilgi, $"{p.ImageCount} görsel", "4–6 görsele tamamla."));
        }
        return issues.OrderBy(i => i.Severity).ThenBy(i => i.Product.Name).ToList();
    }

    public static bool IsAdEligible(MarketplaceProduct p) =>
        !p.Archived && !LicenseRiskTerms.Any(p.Name.ToLowerInvariant().Contains)
                    && !SocialIssueTerms.Any(p.Name.ToLowerInvariant().Contains);
}
