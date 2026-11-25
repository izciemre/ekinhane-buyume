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


def test_otomatik_ve_mail_ayari():
    yedekleme.otomatik_kaydet("F", [(kesif.Cihaz("Dahua", "1.2.3.4"), "admin", "gizli")], 5, "10:30")
    oto = yedekleme.otomatik_ayar()
    assert oto["gun"] == 5 and oto["cihazlar"][0]["sifre"] != "gizli"
    yedekleme.mail_ayari_kaydet({"api_anahtari": "xkeysib-test", "gonderen_adres": "a@b.c",
                                 "alicilar": ["x@y.z"], "smtp": {}})
    ayar = yedekleme.mail_ayari_al()
    assert ayar["api_anahtari"] == "xkeysib-test" and ayar["alicilar"] == ["x@y.z"]
    assert "xkeysib-test" not in open(yollar.config_yolu(), encoding="utf-8").read()
    assert len(yedekleme.yedek_gecmisi()) >= 0


def test_erisilemeyen_cihaz_hizli_hata():
    import socket
    import time
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()  # kapalı port
    bas = time.time()
    sonuc = yedekleme.bir_cihazi_yedekle(kesif.Cihaz("Hikvision", "127.0.0.1", http_port=port), "a", "b")
    assert not sonuc["basari"] and "bağlanılamadı" in sonuc["hata"]
    assert time.time() - bas < 5
