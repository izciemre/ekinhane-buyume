import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nvr_yedekleme import kesif, xm, yollar  # noqa: E402
from tests import sahte_xm  # noqa: E402

yollar._veri_klasoru = tempfile.mkdtemp()
from nvr_yedekleme import yedekleme  # noqa: E402


def test_sofia_hash():
    assert xm.sofia_hash("123456") == "nTBCS19C"
    assert xm.sofia_hash("") == "tlJwpbo6"


def test_xm_ip():
    assert xm._xm_ip("0x6701A8C0") == "192.168.1.103"
    assert xm._xm_ip("0x00FFFFFF") == "255.255.255.0"


def test_xm_siniflandirma():
    assert kesif.Cihaz("Xiongmai", "10.0.0.5", model="XVR5108").kayit_cihazi


def test_xm_uctan_uca():
    sunucu, port = sahte_xm.baslat()
    try:
        cihaz = kesif.Cihaz("Xiongmai", "127.0.0.1")
        cihaz.dvrip_port = port
        sonuc = yedekleme.bir_cihazi_yedekle(cihaz, "admin", "Parola1", "XM Test")
        assert sonuc["basari"], sonuc["hata"]
        veri = sonuc["veri"]
        d = dict(veri["sistem"])
        assert veri["marka"] == "Xiongmai"
        assert d["Model"] == "XVR5108" and d["Seri No"] == "a166379674a3b447"
        assert veri["ag"][0]["IP Adresi"] == "192.168.1.103"
        assert veri["ag"][0]["Alt Ağ Maskesi"] == "255.255.255.0"
        assert veri["ag"][0]["Varsayılan Ağ Geçidi"] == "192.168.1.1"
        assert len(veri["kameralar"]) == 2 and veri["kameralar"][0]["IP Adresi"] == "192.168.1.201"
        assert veri["kameralar"][0]["Kamera Adı"] == "Giris"
        assert len(veri["diskler"]) == 1 and veri["diskler"][0]["Toplam Alan"] == "3.64 TB"
        assert len(veri["kullanicilar"]) == 2
        assert sonuc.get("pdf") and os.path.exists(sonuc["pdf"])
        # Tüm config bölümlerinin ham JSON'u kaydedildi mi
        ham = os.listdir(os.path.join(sonuc["klasor"], "ham"))
        assert any("SystemInfo" in h for h in ham) and any("Ag_NetCommon" in h for h in ham)
    finally:
        sunucu.shutdown()


def test_xm_yanlis_sifre():
    sunucu, port = sahte_xm.baslat()
    try:
        cihaz = kesif.Cihaz("Xiongmai", "127.0.0.1")
        cihaz.dvrip_port = port
        sonuc = yedekleme.bir_cihazi_yedekle(cihaz, "admin", "yanlis")
        assert not sonuc["basari"] and "şifre" in sonuc["hata"]
    finally:
        sunucu.shutdown()
