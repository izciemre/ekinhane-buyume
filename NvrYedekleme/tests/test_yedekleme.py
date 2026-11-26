import os
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openpyxl import load_workbook  # noqa: E402

from nvr_yedekleme import kesif, yollar  # noqa: E402
from tests import sahte_nvr  # noqa: E402

GECICI = tempfile.mkdtemp()
yollar._veri_klasoru = GECICI
from nvr_yedekleme import yedekleme  # noqa: E402


def _yedekle(marka):
    sunucu, port = sahte_nvr.baslat(marka)
    try:
        cihaz = kesif.Cihaz(marka, "127.0.0.1", http_port=port)
        adimlar = []
        sonuc = yedekleme.bir_cihazi_yedekle(cihaz, "admin", "Sifre123", "Test Firma",
                                             {"varsayilan": "kam123"},
                                             lambda m, y: adimlar.append((m, y)))
        return sonuc, adimlar
    finally:
        sunucu.shutdown()


def test_dahua_uctan_uca():
    sonuc, adimlar = _yedekle("Dahua")
    assert sonuc["basari"], sonuc["hata"]
    assert sonuc["ozet"]["kamera"] == 3 and sonuc["ozet"]["disk"] == 1 and sonuc["ozet"]["bagli"] == 2
    assert adimlar[-1][1] == 100
    veri = sonuc["veri"]
    assert dict(veri["sistem"])["Model"] == "DHI-NVR5216-16P-4KS2E"
    assert dict(veri["sistem"])["Cihaz Adı"] == "MAGAZA-NVR"
    assert veri["kameralar"][0]["Kamera Adı"] == "Giris"
    assert veri["kameralar"][0]["Port"] == "80"
    assert veri["diskler"][0]["Toplam Alan"] == "3.64 TB"
    assert os.path.basename(os.path.dirname(sonuc["klasor"])) == "Test Firma"
    with open(sonuc["csv"], encoding="utf-8-sig") as f:
        icerik = f.read()
    assert '"192.168.1.201","37777"' not in icerik  # Private protokolde HTTP portu yazılır
    assert '"kam123"' in icerik
    isimler = zipfile.ZipFile(sonuc["zip"]).namelist()
    assert not any(n.endswith(".zip") for n in isimler), "zip kendini içermemeli"
    assert any(n.endswith(".xlsx") for n in isimler)
    ws = load_workbook(sonuc["rapor"]).active
    degerler = [c.value for r in ws.iter_rows() for c in r if c.value]
    assert "Sifre123" in degerler and "CİHAZ BİLGİLERİ" in degerler


def test_hikvision_uctan_uca():
    sonuc, _ = _yedekle("Hikvision")
    assert sonuc["basari"], sonuc["hata"]
    veri = sonuc["veri"]
    assert dict(veri["sistem"])["Model"] == "DS-7608NI-K2"
    assert veri["kameralar"][0]["Şifre"] == "kamSifre1"
    assert veri["kameralar"][0]["Bağlantı Durumu"] == "Bağlı"
    assert veri["ag"][0]["IP Adresi"] == "192.168.1.64"
    assert veri["diskler"][0]["Toplam Alan"] == "3.64 TB"


def test_hatali_sifre():
    import http.server
    import threading

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(401); self.end_headers()

        def log_message(self, *a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    sonuc = yedekleme.bir_cihazi_yedekle(kesif.Cihaz("Dahua", "127.0.0.1", http_port=s.server_address[1]),
                                         "admin", "yanlis")
    s.shutdown()
    assert not sonuc["basari"] and "şifre" in sonuc["hata"]


def test_kesif_ayristirma():
    bulunan = {}
    kesif.dahua_isle(b'{"params":{"deviceInfo":{"IPv4Address":{"IPAddress":"10.0.0.5"},'
                     b'"DeviceType":"DHI-NVR4108HS","DeviceClass":"NVR","HttpPort":80,"mac":"aa"}}}',
                     ("10.0.0.5", 37810), bulunan)
    kesif.hik_isle(b'<ProbeMatch><IPv4Address>10.0.0.6</IPv4Address><DeviceDescription>DS-2CD2143'
                   b'</DeviceDescription><DiskNumber>0</DiskNumber><DigitalChannelNum>0</DigitalChannelNum>'
                   b'<MAC>bb</MAC><HttpPort>80</HttpPort></ProbeMatch>', ("10.0.0.6", 37020), bulunan)
    assert bulunan["aa"].kayit_cihazi and bulunan["aa"].sinif == "NVR"
    assert not bulunan["bb"].kayit_cihazi and bulunan["bb"].disk_sayisi == 0


def test_otomatik_ayar():
    yedekleme.otomatik_kaydet("F", [(kesif.Cihaz("Dahua", "127.0.0.1", http_port=1), "admin", "gizli")], 5, "10:30")
    oto = yedekleme.otomatik_ayar()
    assert oto["gun"] == 5 and oto["cihazlar"][0]["sifre"] != "gizli"
    assert "gizli" not in open(yollar.config_yolu(), encoding="utf-8").read()
    assert yedekleme.otomatik_calis()[0]["basari"] is False  # kapalı port


def test_erisilemeyen_cihaz_hizli_hata():
    import socket
    import time
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()  # kapalı port
    bas = time.time()
    sonuc = yedekleme.bir_cihazi_yedekle(kesif.Cihaz("Hikvision", "127.0.0.1", http_port=port), "a", "b")
    assert not sonuc["basari"] and "bağlanılamadı" in sonuc["hata"]
    assert time.time() - bas < 5


def test_saglik_kontrol_ve_pdf():
    from nvr_yedekleme import analiz
    import os as _os
    sonuc, _ = _yedekle("Dahua")
    veri = sonuc["veri"]
    # 1 kamera bağlı değil (0.0.0.0 slotu atlanır, 3 kameradan biri Unconnect)
    en_kotu, uyarilar = analiz.saglik_ozeti(veri)
    assert any("bağlı değil" in m for _o, m in uyarilar)
    # PDF üretildi mi
    assert sonuc.get("pdf") and _os.path.exists(sonuc["pdf"]) and _os.path.getsize(sonuc["pdf"]) > 1000
    assert sonuc.get("saglik") in ("hata", "uyari", "bilgi")
    # veri.json kaydedildi mi
    assert _os.path.exists(_os.path.join(sonuc["klasor"], "veri.json"))


def test_karsilastir():
    from nvr_yedekleme import analiz
    import copy
    a, _ = _yedekle("Dahua")
    eski = copy.deepcopy(a["veri"])
    yeni = copy.deepcopy(a["veri"])
    # bir kamera çıkar, birinin IP'sini değiştir, firmware değiştir
    yeni["kameralar"].pop()
    yeni["kameralar"][0]["IP Adresi"] = "10.0.0.99"
    yeni["sistem"] = [(k, "9.9.9" if k == "Yazılım Sürümü" else v) for k, v in yeni["sistem"]]
    fark = analiz.karsilastir(eski, yeni)
    turler = [t for t, _ in fark]
    assert "cikar" in turler and "degis" in turler
    assert any("10.0.0.99" in m for _t, m in fark)


def test_kimlik_defteri():
    c = kesif.Cihaz("Dahua", "192.168.5.10", mac="AA:BB:CC:11:22:33")
    yedekleme.cihaz_kimligi_kaydet(c, "operator", "GizliParola!")
    kadi, sifre = yedekleme.cihaz_kimligi_al(c)
    assert kadi == "operator" and sifre == "GizliParola!"
    # düz metin dosyada görünmemeli
    assert "GizliParola!" not in open(yollar.config_yolu(), encoding="utf-8").read()
    # MAC aynıysa IP değişse de bulunur
    c2 = kesif.Cihaz("Dahua", "192.168.5.250", mac="AA:BB:CC:11:22:33")
    assert yedekleme.cihaz_kimligi_al(c2)[1] == "GizliParola!"
    yedekleme.cihaz_kimligi_sil(c)
    assert yedekleme.cihaz_kimligi_al(c) == (None, None)


def test_saklama_temizlik():
    import os as _os
    firma_kok = _os.path.join(yollar.yedek_kok(), "SaklamaTest")
    _os.makedirs(firma_kok, exist_ok=True)
    ip = "192.168.9.9"
    for g in range(1, 6):  # 5 yedek: 2026-01-0X
        _os.makedirs(_os.path.join(firma_kok, "2026-01-0%d_1000_%s" % (g, ip)), exist_ok=True)
    yedekleme.saklama_kaydet(adet=2, gun=0)
    silinen = yedekleme.eski_yedekleri_temizle(firma_kok, ip)
    kalan = [d for d in _os.listdir(firma_kok) if ip in d]
    assert silinen == 3 and len(kalan) == 2
    assert "2026-01-05_1000_%s" % ip in kalan  # en yeniler kalır
    yedekleme.saklama_kaydet(adet=0, gun=0)  # kapat


def test_lokasyon_ozeti():
    ozet = yedekleme.lokasyon_ozeti()
    assert isinstance(ozet, list)
    assert any(o["firma"] == "Test Firma" for o in ozet)
    for o in ozet:
        assert o["cihaz_sayisi"] >= 1 and o["son_yedek"] is not None


def test_siniflandirma():
    # Boş modelli Hikvision kamera (SADP'de disk/kanal yok) → kayıt cihazı DEĞİL
    kam = kesif.Cihaz("Hikvision", "10.0.0.135", model="", disk_sayisi=0, kanal_sayisi=0)
    assert not kam.kayit_cihazi and not kam.elle_eklendi
    # Hikvision NVR
    assert kesif.Cihaz("Hikvision", "10.0.0.5", model="DS-7608NI-K2").kayit_cihazi
    # Hikvision IP kamera modeli
    assert not kesif.Cihaz("Hikvision", "10.0.0.6", model="DS-2CD2143G0-I").kayit_cihazi
    # Dahua XVR / NVR / kamera
    assert kesif.Cihaz("Dahua", "10.0.1.42", model="DH-XVR1B04-I/T").kayit_cihazi
    assert kesif.Cihaz("Dahua", "10.0.0.252", model="DHI-NVR5864-EI").kayit_cihazi
    assert not kesif.Cihaz("Dahua", "10.0.0.9", model="IPC-HFW2431S").kayit_cihazi
    # Elle eklenen (model bilinmiyor) → kayıt cihazı varsayılır
    assert kesif.Cihaz("Dahua", "10.0.0.99", elle_eklendi=True).elle_eklendi


def test_ping_satir_cozumle():
    from nvr_yedekleme.gui.ping_penceresi import satir_cozumle
    assert satir_cozumle("192.168.1.10 yanıtı: bayt=32 süre=3ms TTL=64") == ("ok", 3.0)
    assert satir_cozumle("192.168.1.10 yanıtı: bayt=32 süre<1ms TTL=64") == ("ok", 1.0)
    assert satir_cozumle("Reply from 10.0.0.5: bytes=32 time=12ms TTL=128") == ("ok", 12.0)
    assert satir_cozumle("64 bytes from 10.0.0.5: icmp_seq=1 ttl=64 time=0.045 ms") == ("ok", 0.045)
    assert satir_cozumle("İstek zaman aşımına uğradı.") == ("hata", None)
    assert satir_cozumle("Request timed out.") == ("hata", None)
    assert satir_cozumle("192.168.1.1 yanıtı: Hedef ana bilgisayara ulaşılamıyor.") == ("hata", None)
    assert satir_cozumle("Pinging 10.0.0.5 with 32 bytes of data:") == (None, None)


def test_sirali_ip_ve_kimlik():
    from nvr_yedekleme import ip_degistir as ipd
    assert ipd.sirali_ipler("192.168.1.100", 4, dolu={"192.168.1.101", "192.168.1.103"}) == [
        "192.168.1.100", "192.168.1.102", "192.168.1.104", "192.168.1.105"]
    try:
        ipd.sirali_ipler("192.168.1.253", 3)
        assert False, "ağ dışına taşmalıydı"
    except ipd.IpHatasi:
        pass
    assert ipd.ayni_agda("192.168.1.50", "192.168.1.1", "255.255.255.0")
    assert not ipd.ayni_agda("192.168.2.50", "192.168.1.1", "255.255.255.0")
    a = kesif.Cihaz("Hikvision", "10.0.0.5", mac="C0-56-E3-AA-BB-CC")
    b = kesif.Cihaz("Dahua", "10.0.0.5", mac="3c:ef:8c:11:22:33")
    assert a.anahtar != b.anahtar and a.anahtar == "mac:c056e3aabbcc"
    bulunan = {}
    kesif.hik_isle(b'<ProbeMatch><IPv4Address>10.0.0.6</IPv4Address><IPv4SubnetMask>255.255.0.0'
                   b'</IPv4SubnetMask><IPv4Gateway>10.0.0.1</IPv4Gateway><MAC>bb</MAC></ProbeMatch>',
                   ("10.0.0.6", 37020), bulunan)
    assert bulunan["bb"].maske == "255.255.0.0" and bulunan["bb"].gecit == "10.0.0.1"


def test_ip_degistir_dahua_ve_hik():
    from nvr_yedekleme import ip_degistir as ipd
    for marka, mac in (("Dahua", "3c:ef:8c:11:22:33"), ("Hikvision", "C0-56-E3-AA-BB-CC")):
        sunucu, port = sahte_nvr.baslat(marka)
        try:
            cihaz = kesif.Cihaz(marka, "127.0.0.1", http_port=port, mac=mac)
            durum, _ = ipd.ip_degistir(cihaz, "admin", "x", "192.168.1.150", "255.255.255.0",
                                       "192.168.1.1", dogrula_sure=0)
            assert durum == "uygulandi"
            yontem, yol, govde = sunucu.istekler[-1]
            if marka == "Dahua":
                assert "Network.eth0.IPAddress=192.168.1.150" in yol
                assert "Network.eth0.DhcpEnable=false" in yol
            else:
                assert yontem == "PUT" and yol.endswith("/interfaces/1/ipAddress")
                assert b"<ipAddress>192.168.1.150</ipAddress>" in govde
                assert b"<addressingType>static</addressingType>" in govde
                assert b"hikvision.com" in govde  # ad alanı korunmalı
            # Başka MAC'li cihaz (IP çakışması) → hiçbir şey değiştirilmemeli
            once = len(sunucu.istekler)
            yanlis = kesif.Cihaz(marka, "127.0.0.1", http_port=port, mac="11:22:33:44:55:66")
            try:
                ipd.ip_degistir(yanlis, "admin", "x", "192.168.1.151", "255.255.255.0",
                                "192.168.1.1", dogrula_sure=0)
                assert False, "çakışmada durmalıydı"
            except ipd.IpHatasi as h:
                assert "başka bir cihaz" in str(h)
            assert len(sunucu.istekler) == once
        finally:
            sunucu.shutdown()


def test_mail_bildirimi_zip_ve_kuyruk():
    import email
    import email.policy
    from nvr_yedekleme import mail_gonder
    from tests import sahte_smtp
    sunucu, port = sahte_smtp.baslat()
    try:
        # gerçek bir yedek al → zip'i mail eki olarak gönder
        sonuc, _ = _yedekle("Hikvision")
        hatali = {"basari": False, "ip": "10.0.0.9", "marka": "Dahua", "ad": "Depo",
                  "hata": "Kullanıcı adı veya şifre hatalı"}
        ayar = {"acik": True, "hazir": "Elle gir", "sunucu": "127.0.0.1", "port": port,
                "guvenlik": "yok", "kullanici": "yedek@firma.com.tr", "sifre": "dogru",
                "alicilar": "ali@firma.com.tr; veli@firma.com.tr", "ne_zaman": "her",
                "ek_zip": True}
        mail_gonder.kaydet(ayar)
        assert mail_gonder.ayar()["sifre"] == "dogru"  # şifre gizlenip geri açılabiliyor
        assert mail_gonder.yedek_sonucunu_bildir("Test Firma", [sonuc, hatali]) == "gonderildi"
        gelen = sunucu.gelenler[-1]
        assert len(gelen["kime"]) == 2
        m = email.message_from_bytes(gelen["veri"], policy=email.policy.default)
        assert "1 cihaz yedeklenemedi" in m["Subject"] and "Test Firma" in m["Subject"]
        ekler = [p.get_filename() for p in m.iter_attachments()]
        assert ekler == [os.path.basename(sonuc["zip"])]
        govde = m.get_body(("plain",)).get_content()
        assert "10.0.0.9" in govde and "şifre hatalı" in govde

        # yalnızca sorun olunca: sorunsuz yedekte mail gitmemeli
        ayar["ne_zaman"] = "sorun"
        mail_gonder.kaydet(ayar)
        temiz = dict(sonuc, saglik="bilgi", eksik=[])
        assert mail_gonder.yedek_sonucunu_bildir("Test Firma", [temiz]) == "gerek_yok"

        # yanlış şifre → kuyruğa alınır, düzelince kuyruk gönderilir
        ayar.update(ne_zaman="her", sifre="yanlis")
        mail_gonder.kaydet(ayar)
        try:
            mail_gonder.test_gonder(mail_gonder.ayar())
            assert False, "yanlış şifrede hata vermeliydi"
        except mail_gonder.MailHatasi as h:
            assert "uygulama şifresi" in str(h)
        once = len(sunucu.gelenler)
        assert mail_gonder.yedek_sonucunu_bildir("Test Firma", [hatali]) == "kuyruk"
        assert mail_gonder.kuyruk_sayisi() == 1 and len(sunucu.gelenler) == once
        ayar["sifre"] = "dogru"
        mail_gonder.kaydet(ayar)
        assert mail_gonder.kuyrugu_gonder() == (1, 0)
        assert len(sunucu.gelenler) == once + 1
    finally:
        mail_gonder.kaydet({"acik": False})
        sunucu.shutdown()


def test_mail_hazir_sunucu():
    from nvr_yedekleme import mail_gonder
    assert mail_gonder.hazir_sunucu("Firma maili (hosting / cPanel)", "a@tise.com.tr") == (
        "mail.tise.com.tr", 465, "ssl")
    assert mail_gonder.hazir_sunucu("Gmail / Google Workspace", "x@gmail.com") == (
        "smtp.gmail.com", 465, "ssl")
