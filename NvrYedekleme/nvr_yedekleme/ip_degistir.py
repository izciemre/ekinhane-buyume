"""Cihazın (kayıt cihazı / kamera) IP adresini değiştirme ve sıralı IP dağıtma.

  Dahua     : /cgi-bin/configManager.cgi?action=setConfig&Network.<arayüz>.IPAddress=...
  Hikvision : PUT /ISAPI/System/Network/interfaces/<id>/ipAddress

Güvenlik: değiştirmeden önce o IP'de yanıt veren cihazın MAC adresi (yoksa seri no)
taramada bulunanla karşılaştırılır. IP çakışmasında istek başka bir cihaza gidebileceği için
eşleşmezse hiçbir şey değiştirilmez.
"""

import ipaddress
import logging
import socket
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from urllib.parse import quote

import requests
from requests.auth import HTTPDigestAuth

from .kesif import mac_normal

log = logging.getLogger("nvr_yedek")
ZAMAN_ASIMI = 8


class IpHatasi(Exception):
    """Kullanıcıya gösterilecek, açıklamalı hata."""


# --------------------------------------------------------------------------- doğrulama

def ip_gecerli(ip):
    try:
        return isinstance(ipaddress.ip_address(ip.strip()), ipaddress.IPv4Address)
    except ValueError:
        return False


def maske_gecerli(maske):
    try:
        ipaddress.IPv4Network("0.0.0.0/%s" % maske.strip())
        return True
    except ValueError:
        return False


def ayni_agda(ip, gecit, maske):
    try:
        ag = ipaddress.IPv4Network("%s/%s" % (ip, maske), strict=False)
        return ipaddress.IPv4Address(gecit) in ag
    except ValueError:
        return False


def sirali_ipler(baslangic, adet, dolu=(), maske="255.255.255.0"):
    """Başlangıçtan itibaren 'dolu' kümesindekileri atlayarak 'adet' IP üretir.

    Ağın ağ/yayın adresine taşarsa IpHatasi verir.
    """
    bas = ipaddress.IPv4Address(baslangic.strip())
    ag = ipaddress.IPv4Network("%s/%s" % (bas, maske), strict=False)
    dolu = {str(d) for d in dolu}
    sonuc, aday = [], bas
    while len(sonuc) < adet:
        if aday not in ag or aday in (ag.network_address, ag.broadcast_address):
            raise IpHatasi("%s ağında %d boş IP kalmadı (%s'den başlayarak)."
                           % (ag, adet, baslangic))
        if str(aday) not in dolu:
            sonuc.append(str(aday))
        aday += 1
    return sonuc


def ip_kullanimda_mi(ip, sure_ms=800):
    """Tek ping ile IP'nin başka bir cihazda kullanılıp kullanılmadığına bakar."""
    if sys.platform == "win32":
        komut = ["ping", "-n", "1", "-w", str(sure_ms), ip]
        bayrak = 0x08000000  # CREATE_NO_WINDOW
    else:
        komut = ["ping", "-c", "1", "-W", str(max(1, sure_ms // 1000)), ip]
        bayrak = 0
    try:
        r = subprocess.run(komut, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL, timeout=sure_ms / 1000 + 3, creationflags=bayrak)
    except (OSError, subprocess.TimeoutExpired):
        return False
    # Windows 'hedef ulaşılamıyor' satırında da 0 döner; gerçek yanıtta TTL bulunur.
    return r.returncode == 0 and b"ttl" in r.stdout.lower()


def port_acik_mi(ip, port, sure=1.5):
    try:
        with socket.create_connection((ip, int(port)), timeout=sure):
            return True
    except OSError:
        return False


# --------------------------------------------------------------------------- cihaz işlemleri

def _oturum(kadi, sifre):
    s = requests.Session()
    s.auth = HTTPDigestAuth(kadi, sifre)
    return s


def _kontrol(r):
    if r.status_code == 401:
        raise IpHatasi("Kullanıcı adı veya şifre hatalı")
    if r.status_code == 403:
        raise IpHatasi("Bu kullanıcının ağ ayarlarını değiştirme yetkisi yok")
    r.raise_for_status()
    return r


def _kimlik_dogrula(cihaz, mac, sn):
    """IP'de yanıt veren cihaz, tabloda seçilen cihaz mı?"""
    bekle_mac = mac_normal(cihaz.mac)
    if bekle_mac and mac_normal(mac):
        if bekle_mac != mac_normal(mac):
            raise IpHatasi("Bu IP'de başka bir cihaz yanıt verdi (MAC %s). IP çakışması var; "
                           "diğer cihazın kablosunu geçici olarak çıkarıp tekrar deneyin." % mac)
        return
    if cihaz.sn and sn:
        a, b = cihaz.sn.strip().upper(), sn.strip().upper()
        if a not in b and b not in a:
            raise IpHatasi("Bu IP'de başka bir cihaz yanıt verdi (seri no %s). IP çakışması "
                           "olabilir." % sn)


def _dahua(cihaz, taban, oturum, yeni_ip, maske, gecit):
    r = _kontrol(oturum.get(taban + "/cgi-bin/configManager.cgi?action=getConfig&name=Network",
                            timeout=ZAMAN_ASIMI))
    kv = {}
    for satir in r.text.splitlines():
        if "=" in satir:
            k, v = satir.split("=", 1)
            kv[k.strip()] = v.strip()
    arayuz = kv.get("table.Network.DefaultInterface") or "eth0"
    mac = kv.get("table.Network.%s.PhysicalAddress" % arayuz, "")
    sn = ""
    if not mac:
        try:
            sn = oturum.get(taban + "/cgi-bin/magicBox.cgi?action=getSerialNo",
                            timeout=ZAMAN_ASIMI).text.split("=", 1)[-1].strip()
        except requests.RequestException:
            pass
    _kimlik_dogrula(cihaz, mac, sn)
    on = "Network.%s." % arayuz
    parametreler = [(on + "IPAddress", yeni_ip), (on + "SubnetMask", maske),
                    (on + "DefaultGateway", gecit), (on + "DhcpEnable", "false")]
    yol = "/cgi-bin/configManager.cgi?action=setConfig&" + "&".join(
        "%s=%s" % (k, quote(v)) for k, v in parametreler)
    try:
        r = _kontrol(oturum.get(taban + yol, timeout=ZAMAN_ASIMI))
    except (requests.ConnectionError, requests.Timeout):
        return "gonderildi"  # cihaz yeni IP'ye geçerken bağlantı kopabilir
    if "ok" not in r.text.strip().lower():
        raise IpHatasi("Cihaz ayarı kabul etmedi: %s" % r.text.strip()[:80])
    return "tamam"


def _hik(cihaz, taban, oturum, yeni_ip, maske, gecit):
    r = _kontrol(oturum.get(taban + "/ISAPI/System/Network/interfaces", timeout=ZAMAN_ASIMI))
    kok = ET.fromstring(r.content)
    ns = kok.tag[1:kok.tag.index("}")] if kok.tag.startswith("{") else ""
    q = (lambda ad: "{%s}%s" % (ns, ad)) if ns else (lambda ad: ad)
    arayuz = kok.find(q("NetworkInterface")) if kok.tag.endswith("NetworkInterfaceList") else kok
    if arayuz is None:
        raise IpHatasi("Cihazın ağ arayüzü okunamadı")
    kimlik = (arayuz.findtext(q("id")) or "1").strip()
    mac = arayuz.findtext("%s/%s" % (q("Link"), q("MACAddress"))) or ""
    sn = ""
    if not mac:
        try:
            bilgi = ET.fromstring(oturum.get(taban + "/ISAPI/System/deviceInfo",
                                             timeout=ZAMAN_ASIMI).content)
            sn = next((e.text or "" for e in bilgi.iter() if e.tag.endswith("serialNumber")), "")
        except (requests.RequestException, ET.ParseError):
            pass
    _kimlik_dogrula(cihaz, mac, sn)

    ip_xml = arayuz.find(q("IPAddress"))
    if ip_xml is None:
        raise IpHatasi("Cihazın IP ayarı okunamadı")

    def ayarla(ebeveyn, ad, deger):
        oge = ebeveyn.find(q(ad))
        if oge is None:
            oge = ET.SubElement(ebeveyn, q(ad))
        oge.text = deger
        return oge

    ayarla(ip_xml, "addressingType", "static")
    ayarla(ip_xml, "ipAddress", yeni_ip)
    ayarla(ip_xml, "subnetMask", maske)
    gw = ip_xml.find(q("DefaultGateway"))
    if gw is None:
        gw = ET.SubElement(ip_xml, q("DefaultGateway"))
    ayarla(gw, "ipAddress", gecit)
    if ns:
        ET.register_namespace("", ns)
    govde = b'<?xml version="1.0" encoding="UTF-8"?>' + ET.tostring(ip_xml)
    try:
        r = _kontrol(oturum.put(taban + "/ISAPI/System/Network/interfaces/%s/ipAddress" % kimlik,
                                data=govde, headers={"Content-Type": "application/xml"},
                                timeout=ZAMAN_ASIMI))
    except (requests.ConnectionError, requests.Timeout):
        return "gonderildi"
    kod = ""
    try:
        cevap = ET.fromstring(r.content)
        kod = next((e.text or "" for e in cevap.iter() if e.tag.endswith("statusCode")), "")
        if kod and kod not in ("1", "7"):
            aciklama = next((e.text or "" for e in cevap.iter() if e.tag.endswith("subStatusCode")),
                            "")
            raise IpHatasi("Cihaz ayarı kabul etmedi (%s)" % (aciklama or kod))
    except ET.ParseError:
        pass
    return "yeniden_baslat" if kod == "7" else "tamam"


def ip_degistir(cihaz, kadi, sifre, yeni_ip, maske, gecit, port=None, dogrula_sure=15):
    """Cihazın IP'sini değiştirir. Dönüş: (durum, açıklama).

    durum: 'tamam' (yeni IP'de yanıt verdi), 'uygulandi' (cihaz kabul etti, yeni IP'ye bu
    bilgisayardan ulaşılamadı), 'yeniden_baslat' (Hikvision yeniden başlatma istiyor).
    Hata durumunda IpHatasi verir.
    """
    for ad, d in (("Yeni IP", yeni_ip), ("Ağ geçidi", gecit)):
        if not ip_gecerli(d):
            raise IpHatasi("%s geçersiz: %s" % (ad, d))
    if not maske_gecerli(maske):
        raise IpHatasi("Alt ağ maskesi geçersiz: %s" % maske)
    port = int(port or cihaz.http_port or 80)
    taban = "http://%s:%d" % (cihaz.ip, port)
    oturum = _oturum(kadi, sifre)
    try:
        if cihaz.marka == "Dahua":
            sonuc = _dahua(cihaz, taban, oturum, yeni_ip, maske, gecit)
        elif cihaz.marka == "Hikvision":
            sonuc = _hik(cihaz, taban, oturum, yeni_ip, maske, gecit)
        else:
            raise IpHatasi("Bu marka için IP değiştirme desteklenmiyor")
    except (requests.ConnectionError, requests.Timeout):
        raise IpHatasi("Cihaza bağlanılamadı (%s). Cihaz bu bilgisayarla aynı ağda olmayabilir."
                       % cihaz.ip) from None
    except requests.RequestException as h:
        raise IpHatasi("Cihaz isteği reddetti: %s" % h) from None
    log.info("IP degistirildi: %s %s -> %s (%s)", cihaz.marka, cihaz.ip, yeni_ip, sonuc)
    if sonuc == "yeniden_baslat":
        return sonuc, "Kabul edildi; cihaz yeniden başlatılınca geçerli olur"
    if dogrula_sure:
        bitis = time.time() + dogrula_sure
        while time.time() < bitis:
            if port_acik_mi(yeni_ip, port):
                return "tamam", "Yeni IP'de yanıt veriyor"
            time.sleep(1)
        return "uygulandi", "Gönderildi; yeni IP'ye bu bilgisayardan ulaşılamadı (farklı ağ olabilir)"
    return "uygulandi", "Gönderildi"
