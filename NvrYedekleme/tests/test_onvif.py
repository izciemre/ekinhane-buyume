import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nvr_yedekleme import kesif, onvif, yollar  # noqa: E402
from tests import sahte_onvif  # noqa: E402

yollar._veri_klasoru = tempfile.mkdtemp()
from nvr_yedekleme import yedekleme  # noqa: E402


def test_probe_ayristir():
    probe = (b'<Envelope xmlns="http://www.w3.org/2003/05/soap-envelope" '
             b'xmlns:d="http://schemas.xmlsoap.org/ws/2005/04/discovery"><Body><d:ProbeMatches>'
             b'<d:ProbeMatch><d:Scopes>onvif://www.onvif.org/name/Milesight '
             b'onvif://www.onvif.org/hardware/MS-N5016-UPT</d:Scopes>'
             b'<d:XAddrs>http://10.0.0.135/onvif/device_service</d:XAddrs>'
             b'</d:ProbeMatch></d:ProbeMatches></Body></Envelope>')
    b = onvif.probe_ayristir(probe, ("10.0.0.135", 3702))
    assert b["marka"] == "Milesight" and b["ip"] == "10.0.0.135" and b["model"] == "MS-N5016-UPT"
    assert b["xaddr"] == "http://10.0.0.135/onvif/device_service"


def test_onek_maske():
    assert onvif._onek_maske("24") == "255.255.255.0"
    assert onvif._onek_maske("16") == "255.255.0.0"
    assert onvif._onek_maske("") == ""


def test_siniflandirma_milesight():
    assert kesif.Cihaz("Milesight", "10.0.0.135", model="MS-N5016-UPT").kayit_cihazi
    assert not kesif.Cihaz("Milesight", "10.0.0.50", model="MS-C2962-FPB").kayit_cihazi


def test_onvif_uctan_uca():
    sunucu, port = sahte_onvif.baslat()
    try:
        cihaz = kesif.Cihaz("Milesight", "127.0.0.1", http_port=port,
                            xaddr="http://127.0.0.1:%d/onvif/device_service" % port)
        sonuc = yedekleme.bir_cihazi_yedekle(cihaz, "admin", "Parola1", "Milesight Test")
        assert sonuc["basari"], sonuc["hata"]
        veri = sonuc["veri"]
        d = dict(veri["sistem"])
        assert veri["marka"] == "Milesight"
        assert d["Model"] == "MS-N5016-UPT" and d["Seri No"] == "MS1234567890"
        assert veri["ag"][0]["IP Adresi"] == "10.0.0.135"
        assert veri["ag"][0]["Alt Ağ Maskesi"] == "255.255.255.0"
        assert veri["ag"][0]["Varsayılan Ağ Geçidi"] == "10.0.0.1"
        g = dict(veri["ag_genel"])
        assert g["Cihaz Adı (Hostname)"] == "NVR-MAGAZA" and g["RTSP Portu"] == "554"
        assert g["NTP Sunucusu"] == "pool.ntp.org"
        assert len(veri["kameralar"]) == 2 and veri["kameralar"][0]["Kodek"] == "H265"
        assert veri["kameralar"][0]["Çözünürlük"] == "2592x1944"
        assert len(veri["kullanicilar"]) == 2
        assert sonuc["ozet"]["kamera"] == 2
        assert os.path.exists(sonuc["rapor"])  # Excel
        assert sonuc.get("pdf") and os.path.exists(sonuc["pdf"])  # PDF
        # Ham ONVIF XML'leri kaydedildi mi (her şey yedekte dursun)
        ham = os.listdir(os.path.join(sonuc["klasor"], "ham"))
        assert any("Sistem" in h for h in ham) and any("Kameralar" in h for h in ham)
    finally:
        sunucu.shutdown()


def test_onvif_yanlis_sifre():
    import http.server
    import threading

    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            self.send_response(401); self.end_headers()

        def log_message(self, *a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    cihaz = kesif.Cihaz("Milesight", "127.0.0.1", http_port=s.server_address[1],
                        xaddr="http://127.0.0.1:%d/onvif/device_service" % s.server_address[1])
    sonuc = yedekleme.bir_cihazi_yedekle(cihaz, "admin", "yanlis")
    s.shutdown()
    assert not sonuc["basari"] and "şifre" in sonuc["hata"]
