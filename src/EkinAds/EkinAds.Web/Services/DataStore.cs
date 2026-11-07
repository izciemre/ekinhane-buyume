using System.Text.Json;
using EkinAds.Core;

namespace EkinAds.Web.Services;

/// <summary>
/// Basit dosya tabanlı depo (ilk sürüm). Veriler App_Data altında JSON olarak tutulur ve git'e girmez.
/// İleride PostgreSQL'e taşınacak.
/// </summary>
public sealed class DataStore
{
    private readonly string _dir;
    private readonly Lock _lock = new();
    private static readonly JsonSerializerOptions Json = new() { WriteIndented = true };

    public BusinessSettings Settings { get; private set; }
    public List<PackageResult> Packages { get; private set; }
    public List<MarketplaceProduct> Products { get; private set; }
    public List<string> ImportLog { get; private set; }
    public PriceTest? PriceTest { get; private set; }

    public event Action? Changed;

    public string DataDirectory => _dir;

    /// <summary>
    /// Veri klasörü: "DataDir" ayarı (ortam değişkeni) verilmişse o klasör, yoksa App_Data.
    /// İki bilgisayarda aynı verinin görünmesi için OneDrive / Google Drive klasörü verilebilir.
    /// </summary>
    public DataStore(IWebHostEnvironment env, IConfiguration config)
    {
        var configured = config["DataDir"];
        _dir = string.IsNullOrWhiteSpace(configured) ? Path.Combine(env.ContentRootPath, "App_Data") : Path.GetFullPath(configured);
        Directory.CreateDirectory(_dir);
        Settings = Load<BusinessSettings>("settings.json") ?? new BusinessSettings();
        Packages = Load<List<PackageResult>>("packages.json") ?? [];
        Products = Load<List<MarketplaceProduct>>("products.json") ?? [];
        ImportLog = Load<List<string>>("import-log.json") ?? [];
        PriceTest = Load<PriceTest>("price-test.json");
    }

    /// <summary>Dosya türünü kendisi anlayıp doğru içe aktarmayı çalıştırır.</summary>
    public string ImportAny(Stream xlsx, string fileName) => Importers.Detect(xlsx) switch
    {
        ExcelKind.TrendyolSettlement => ImportTrendyolSettlement(xlsx, fileName),
        ExcelKind.TrendyolProducts => ImportProducts(xlsx, fileName, Channel.Trendyol),
        ExcelKind.HepsiburadaSettlement => ImportHepsiburadaSettlement(xlsx, fileName),
        _ => ImportProducts(xlsx, fileName, Channel.Hepsiburada),
    };

    public string ImportTrendyolSettlement(Stream xlsx, string fileName)
    {
        var s = Importers.ReadTrendyolSettlement(xlsx, fileName);
        var packages = Summaries.FromTrendyol(s, Settings);
        lock (_lock)
        {
            var keys = packages.Select(p => (p.Channel, p.OrderNo)).ToHashSet();
            Packages.RemoveAll(p => keys.Contains((p.Channel, p.OrderNo)));
            Packages.AddRange(packages);
            return Log($"Trendyol hakediş: {fileName} → {packages.Count} sipariş");
        }
    }

    public string ImportHepsiburadaSettlement(Stream xlsx, string fileName)
    {
        var packages = Summaries.FromHepsiburada(Importers.ReadHepsiburadaSettlement(xlsx), Settings);
        return AddPackages(packages, $"Hepsiburada hakediş: {fileName} → {packages.Count} sipariş");
    }

    private string AddPackages(List<PackageResult> packages, string message)
    {
        lock (_lock)
        {
            var keys = packages.Select(p => (p.Channel, p.OrderNo)).ToHashSet();
            Packages.RemoveAll(p => keys.Contains((p.Channel, p.OrderNo)));
            Packages.AddRange(packages);
            return Log(message);
        }
    }

    public string ImportProducts(Stream xlsx, string fileName, Channel channel)
    {
        var list = channel == Channel.Trendyol ? Importers.ReadTrendyolProducts(xlsx) : Importers.ReadHepsiburadaProducts(xlsx);
        lock (_lock)
        {
            Products.RemoveAll(p => p.Channel == channel);
            Products.AddRange(list);
            return Log($"{channel} ürün listesi: {fileName} → {list.Count} ürün");
        }
    }

    public void SaveSettings(BusinessSettings settings)
    {
        lock (_lock) { Settings = settings; Save("settings.json", Settings); }
        Changed?.Invoke();
    }

    public void SavePriceTest(PriceTest? test)
    {
        lock (_lock)
        {
            PriceTest = test;
            if (test is null) File.Delete(Path.Combine(_dir, "price-test.json"));
            else Save("price-test.json", test);
        }
        Changed?.Invoke();
    }

    private string Log(string message)
    {
        var line = $"{DateTime.Now:dd.MM.yyyy HH:mm} — {message}";
        ImportLog.Insert(0, line);
        Save("packages.json", Packages);
        Save("products.json", Products);
        Save("import-log.json", ImportLog);
        Changed?.Invoke();
        return message;
    }

    /// <summary>Başka bilgisayarda (bulut klasörü üzerinden) yapılan değişiklikleri yeniden okur.</summary>
    public void Reload()
    {
        lock (_lock)
        {
            Settings = Load<BusinessSettings>("settings.json") ?? Settings;
            Packages = Load<List<PackageResult>>("packages.json") ?? Packages;
            Products = Load<List<MarketplaceProduct>>("products.json") ?? Products;
            ImportLog = Load<List<string>>("import-log.json") ?? ImportLog;
            PriceTest = Load<PriceTest>("price-test.json");
        }
        Changed?.Invoke();
    }

    private T? Load<T>(string name)
    {
        var path = Path.Combine(_dir, name);
        if (!File.Exists(path)) return default;
        try { return JsonSerializer.Deserialize<T>(File.ReadAllText(path), Json); }
        catch (JsonException) { return default; }
    }

    private void Save<T>(string name, T value)
    {
        var path = Path.Combine(_dir, name);
        var tmp = path + ".tmp";
        File.WriteAllText(tmp, JsonSerializer.Serialize(value, Json));
        File.Move(tmp, path, overwrite: true);
    }
}
