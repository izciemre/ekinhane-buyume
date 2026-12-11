"""Ağda Dahua ve Hikvision cihazlarını bulma.

  Dahua     : DHIP "DHDiscover.search" — UDP 37810, multicast 239.255.255.251 + broadcast
  Hikvision : SADP <Probe>          — UDP 37020, multicast 239.255.255.250 + broadcast
"""

import json
import logging
import re
import select
import socket
import struct
import threading
import time
import uuid
import xml.etree.ElementTree as ET

import requests

TARAMA_SURESI = 4.0
log = logging.getLogger("nvr_yedek")

KAYIT_DESENI = re.compile(
    r"\b(?:NVR|DVR|XVR|HCVR|HDVR|EVS)(?:\b|\d)|\bi?DS-[789]\d|\bi?DS-9[6-9]|\bMS-N\d", re.I)
# Belirgin kamera / kapı paneli / zil modelleri (kayıt cihazı DEĞİL)
KAMERA_DESENI = re.compile(
    r"\b(IPC|ITC|SD|PTZ|VTO|VTH|VTS)\b|\bi?DS-2[A-Z]|\bDH-IPC|\bDS-K|\bMS-C\d", re.I)


class Cihaz:
    def __init__(self, marka, ip, model="", sn="", ad="", http_port=80, sinif="",
                 disk_sayisi=None, kanal_sayisi=None, mac="", elle_eklendi=False, maske="",
                 gecit="", xaddr=""):
        self.marka = marka
        self.ip = ip
        self.model = model
        self.sn = sn
        self.ad = ad
        self.http_port = http_port or 80
        self.sinif = sinif
        self.disk_sayisi = disk_sayisi
        self.kanal_sayisi = kanal_sayisi
        self.mac = mac
        self.elle_eklendi = elle_eklendi  # IP ile elle eklenenler yedeklenmek istenir
        self.maske = maske   # alt ağ maskesi (keşiften)
        self.gecit = gecit   # varsayılan ağ geçidi (keşiften)
        self.xaddr = xaddr   # ONVIF device_service adresi (Milesight/ONVIF cihazlar)
        self.dvrip_port = 34567  # Xiongmai/Sofia (DVRIP) portu

    @property
    def anahtar(self):
        """Cihazı IP'den bağımsız tanımlar (aynı IP'li iki cihaz = IP çakışması)."""
        mac = mac_normal(self.mac)
        if mac:
            return "mac:" + mac
        if self.sn:
            return "sn:" + self.sn.strip().upper()
        return "ip:" + self.ip

    @property
    def kayit_cihazi(self):
        """NVR/DVR/XVR mi, yoksa kamera/diğer cihaz mı? (keşif bilgisinden tahmin)"""
        metin = "%s %s" % (self.sinif or "", self.model or "")
        if KAYIT_DESENI.search(metin):
            return True
        # Belirgin kamera/diğer cihaz modelleri → kayıt cihazı değil
        if KAMERA_DESENI.search(metin):
            return False
        if (self.sinif or "").upper().startswith(("IPC", "ITC", "VTO", "VTH", "VMS", "ACS")):
            return False
        if self.disk_sayisi and self.disk_sayisi > 0:
            return True
        if self.kanal_sayisi and self.kanal_sayisi > 1:
            return True
        return False

    def __str__(self):
        parca = [self.marka.ljust(9), self.ip.ljust(15), (self.model or self.sinif or "?").ljust(26)]
        if self.ad and self.ad not in (self.model, self.sn):
            parca.append("(%s)" % self.ad)
        if self.sn:
            parca.append("SN:%s" % self.sn)
        return "  ".join(parca)


def mac_normal(mac):
    """'C0-56-E3-AA-BB-CC' / 'c0:56:e3:aa:bb:cc' → 'c056e3aabbcc'"""
    temiz = re.sub(r"[^0-9a-fA-F]", "", mac or "").lower()
    return temiz if len(temiz) == 12 and temiz != "000000000000" else ""


def ip_sirasi(cihaz):
    parcalar = cihaz.ip.split(".")
    return tuple(int(p) if p.isdigit() else 0 for p in parcalar) if len(parcalar) == 4 else (0,)


def yerel_ipler():
    ipler = set()
    try:
        for bilgi in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ipler.add(bilgi[4][0])
    except socket.gaierror:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ipler.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    return {ip for ip in ipler if not ip.startswith("127.") and not ip.startswith("169.254.")}


def yayin_adresleri(ip):
    parcalar = ip.split(".")
    if len(parcalar) != 4:
        return []
    return ["255.255.255.255", "%s.%s.%s.255" % tuple(parcalar[:3]), "%s.%s.255.255" % tuple(parcalar[:2])]


def _soket_ac(yerel_ip, multicast_grup=None, sabit_port=None):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        try:
            s.bind((yerel_ip, sabit_port or 0))
        except OSError:
            s.bind((yerel_ip, 0))
        if multicast_grup:
            try:
                s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
                s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(yerel_ip))
                s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP,
                             socket.inet_aton(multicast_grup) + socket.inet_aton(yerel_ip))
            except OSError:
                pass
        s.setblocking(False)
        return s
    except OSError as hata:
        log.debug("Soket acilamadi (%s): %s", yerel_ip, hata)
        return None


def _yanitlari_topla(soketler, sure, isleyici, iptal=None):
    bitis = time.time() + sure
    while time.time() < bitis:
        if iptal and iptal.is_set():
            return
        hazir, _, _ = select.select(soketler, [], [], 0.3)
        for s in hazir:
            try:
                veri, adres = s.recvfrom(65535)
            except OSError:
                continue
            try:
                isleyici(veri, adres)
            except Exception:  # noqa: BLE001
                log.debug("Yanit ayristirilamadi: %s", adres, exc_info=True)


def _dhip_paket(icerik):
    return (b"\x20\x00\x00\x00DHIP" + struct.pack("<II", 0, 0) + struct.pack("<I", len(icerik))
            + b"\x00\x00\x00\x00" + struct.pack("<I", len(icerik)) + b"\x00\x00\x00\x00" + icerik)


def dahua_isle(veri, adres, bulunan):
    if len(veri) > 32 and veri[4:8] == b"DHIP":
        veri = veri[32:]
    metin = veri.decode("utf-8", "ignore").strip("\x00").strip()
    if not metin.startswith("{"):
        return
    bilgi = json.loads(metin).get("params", {}).get("deviceInfo", {})
    if not bilgi:
        return
    ag = bilgi.get("IPv4Address", {}) or {}
    ip = ag.get("IPAddress") or adres[0]
    try:
        port = int(bilgi.get("HttpPort") or 80)
    except (TypeError, ValueError):
        port = 80
    bulunan[bilgi.get("mac") or ip] = Cihaz(
        marka="Dahua", ip=ip, model=bilgi.get("DeviceType", ""), sn=bilgi.get("SerialNo", ""),
        ad=bilgi.get("MachineName", ""), http_port=port, sinif=bilgi.get("DeviceClass", ""),
        mac=bilgi.get("mac", ""), maske=ag.get("SubnetMask", ""), gecit=ag.get("DefaultGateway", ""))


def dahua_tara(sure=TARAMA_SURESI, iptal=None):
    bulunan = {}
    icerik = json.dumps({"method": "DHDiscover.search", "params": {"mac": "", "uni": 1}}).encode()
    paketler = [icerik, _dhip_paket(icerik)]
    soketler = []
    for yerel in yerel_ipler():
        s = _soket_ac(yerel, multicast_grup="239.255.255.251")
        if not s:
            continue
        soketler.append(s)
        hedefler = yayin_adresleri(yerel) + ["239.255.255.251"]
        for _ in range(2):
            for hedef in hedefler:
                for paket in paketler:
                    try:
                        s.sendto(paket, (hedef, 37810))
                    except OSError:
                        pass
    if not soketler:
        log.warning("Dahua taramasi icin kullanilabilir ag karti bulunamadi")
        return []
    _yanitlari_topla(soketler, sure, lambda v, a: dahua_isle(v, a, bulunan), iptal)
    for s in soketler:
        s.close()
    return list(bulunan.values())


def hik_isle(veri, _adres, bulunan):
    metin = veri.decode("utf-8", "ignore")
    if "<ProbeMatch>" not in metin:
        return
    kok = ET.fromstring(metin)

    def deger(etiket):
        oge = kok.find(".//" + etiket)
        return (oge.text or "").strip() if oge is not None and oge.text else ""

    def sayi(etiket):
        d = deger(etiket)
        return int(d) if d.isdigit() else None

    ip = deger("IPv4Address")
    if not ip:
        return
    try:
        port = int(deger("HttpPort") or 80)
    except ValueError:
        port = 80
    # Hikvision'da cihaz sınıfı yok; kayıt cihazı olup olmadığı disk/kanal sayısıyla tahmin edilir.
    bulunan[deger("MAC") or ip] = Cihaz(
        marka="Hikvision", ip=ip, model=deger("DeviceDescription"), sn=deger("DeviceSN"),
        ad=deger("DeviceName"), http_port=port, disk_sayisi=sayi("DiskNumber"),
        kanal_sayisi=sayi("DigitalChannelNum"), mac=deger("MAC"), maske=deger("IPv4SubnetMask"),
        gecit=deger("IPv4Gateway"))


def hik_tara(sure=TARAMA_SURESI, iptal=None):
    bulunan = {}
    grup, port = "239.255.255.250", 37020
    sorgu = ('<?xml version="1.0" encoding="utf-8"?><Probe><Uuid>%s</Uuid>'
             '<Types>inquiry</Types></Probe>' % str(uuid.uuid4()).upper()).encode()
    soketler = []
    for yerel in yerel_ipler():
        s = _soket_ac(yerel, multicast_grup=grup, sabit_port=port)
        if not s:
            continue
        soketler.append(s)
        for _ in range(2):
            for hedef in [grup] + yayin_adresleri(yerel):
                try:
                    s.sendto(sorgu, (hedef, port))
                except OSError:
                    pass
    if not soketler:
        log.warning("Hikvision taramasi icin kullanilabilir ag karti bulunamadi")
        return []
    _yanitlari_topla(soketler, sure, lambda v, a: hik_isle(v, a, bulunan), iptal)
    for s in soketler:
        s.close()
    return list(bulunan.values())


def onvif_tara(sure=TARAMA_SURESI, iptal=None):
    """ONVIF (Milesight vb.) cihazları WS-Discovery ile bulur → [Cihaz]."""
    from . import onvif
    cihazlar = []
    for b in onvif.ws_discovery_tara(sure, iptal):
        cihazlar.append(Cihaz(marka=b["marka"], ip=b["ip"], model=b.get("model", ""),
                              ad=b.get("ad", ""), xaddr=b.get("xaddr", "")))
    return cihazlar


def agi_tara(sure=TARAMA_SURESI, iptal=None):
    """Dahua, Hikvision ve ONVIF (Milesight) taramasını paralel yapar, IP sırasına göre döner."""
    sonuclar = {}

    def calis(ad, fonk):
        try:
            sonuclar[ad] = fonk(sure, iptal)
        except Exception:  # noqa: BLE001
            log.exception("%s taramasi hata verdi", ad)
            sonuclar[ad] = []

    isler = [threading.Thread(target=calis, args=(ad, fonk), daemon=True)
             for ad, fonk in (("dahua", dahua_tara), ("hik", hik_tara), ("onvif", onvif_tara))]
    for i in isler:
        i.start()
    for i in isler:
        i.join()

    yerli = sonuclar.get("dahua", []) + sonuclar.get("hik", [])
    yerli_ip = {c.ip for c in yerli}
    # ONVIF'te bulunan Dahua/Hikvision cihazlar yerli taramayla zaten tam alınır; ONVIF
    # kopyasını ele (aynı IP veya marka Dahua/Hikvision ise).
    onvif_ek = [c for c in sonuclar.get("onvif", [])
                if c.ip not in yerli_ip and c.marka not in ("Dahua", "Hikvision")]
    return sorted(yerli + onvif_ek, key=ip_sirasi)


def marka_tespit(ip, port=80):
    taban = "http://%s:%s" % (ip, port)
    try:
        r = requests.get(taban + "/cgi-bin/magicBox.cgi?action=getDeviceType", timeout=6)
        if r.status_code == 401:
            return "Dahua"
    except requests.RequestException:
        pass
    try:
        r = requests.get(taban + "/ISAPI/System/deviceInfo", timeout=6)
        if r.status_code == 401 or "<DeviceInfo" in r.text:
            return "Hikvision"
    except requests.RequestException:
        pass
    # ONVIF (Milesight vb.)
    try:
        from . import onvif
        if onvif.erisilebilir_mi(ip, port):
            return "Milesight"
    except Exception:  # noqa: BLE001
        pass
    # Xiongmai / XMEye / Sofia (DVRIP, port 34567) — ONVIF'siz ucuz DVR/NVR
    try:
        from . import xm
        if xm.erisilebilir_mi(ip):
            return "Xiongmai"
    except Exception:  # noqa: BLE001
        pass
    return ""
