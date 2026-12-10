"""ONVIF desteği — Milesight ve diğer ONVIF uyumlu cihazlar.

  Keşif  : WS-Discovery (UDP 3702, multicast 239.255.255.250) — Probe gönderir,
           ProbeMatch yanıtlarından marka/model/IP çıkarır.
  Veri   : ONVIF SOAP (GetDeviceInformation / GetNetworkInterfaces / GetProfiles)
           WS-Security UsernameToken (PasswordDigest) ile kimlik doğrulama.

Not: Dahua/Hikvision'ın aksine ONVIF standart bir arayüzdür; disk/RAID gibi üretici
ayrıntılarını genelde vermez. Milesight NVR/kamera için cihaz bilgisi, ağ ayarları ve
kanal/kamera listesi alınır.
"""

import base64
import datetime as dt
import hashlib
import logging
import os
import re
import socket
import struct
import uuid
import xml.etree.ElementTree as ET

import requests

log = logging.getLogger("nvr_yedek")

WS_DISCOVERY_GRUP = "239.255.255.250"
WS_DISCOVERY_PORT = 3702

_PROBE = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<e:Envelope xmlns:e="http://www.w3.org/2003/05/soap-envelope"'
    ' xmlns:w="http://schemas.xmlsoap.org/ws/2004/08/addressing"'
    ' xmlns:d="http://schemas.xmlsoap.org/ws/2005/04/discovery">'
    '<e:Header>'
    '<w:MessageID>uuid:%s</w:MessageID>'
    '<w:To e:mustUnderstand="true">urn:schemas-xmlsoap-org:ws:2005:04:discovery</w:To>'
    '<w:Action e:mustUnderstand="true">'
    'http://schemas.xmlsoap.org/ws/2005/04/discovery/Probe</w:Action>'
    '</e:Header><e:Body><d:Probe/></e:Body></e:Envelope>')


def _ns_sil(metin):
    """XML'deki ad alanlarını (namespace) temizler; etiketlere sade erişim için."""
    metin = re.sub(r"\sxmlns(:\w+)?=\"[^\"]*\"", "", metin)
    metin = re.sub(r"<(/?)\w+:", r"<\1", metin)
    return metin


def _yerel_ipler():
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


def _scope_deger(scopes, anahtar):
    """onvif://www.onvif.org/<anahtar>/<deger> içinden <deger> döndürür."""
    for s in scopes.split():
        e = re.search(r"/%s/([^/\s]+)" % re.escape(anahtar), s)
        if e:
            return requests.utils.unquote(e.group(1))
    return ""


def probe_ayristir(veri, adres):
    """ProbeMatch yanıtından (marka, ip, model, xaddr, scopes) çıkarır veya None."""
    metin = veri.decode("utf-8", "ignore")
    if "ProbeMatch" not in metin:
        return None
    try:
        kok = ET.fromstring(_ns_sil(metin))
    except ET.ParseError:
        return None
    eslesme = kok.find(".//ProbeMatch")
    if eslesme is None:
        return None
    xaddrs = (eslesme.findtext(".//XAddrs") or "").strip()
    scopes = (eslesme.findtext(".//Scopes") or "").strip()
    xaddr = next((u for u in xaddrs.split() if u.startswith("http")), "")
    ip = adres[0]
    e = re.search(r"https?://([\d.]+)", xaddr)
    if e:
        ip = e.group(1)
    ad = _scope_deger(scopes, "name")
    donanim = _scope_deger(scopes, "hardware")
    marka = _marka_belirle(ad, donanim, xaddr, scopes)
    return {"marka": marka, "ip": ip, "model": donanim or ad, "ad": ad,
            "xaddr": xaddr, "scopes": scopes}


def _marka_belirle(ad, donanim, xaddr, scopes):
    birlesik = " ".join([ad, donanim, xaddr, scopes]).lower()
    if "milesight" in birlesik:
        return "Milesight"
    if "dahua" in birlesik:
        return "Dahua"
    if "hikvision" in birlesik or "hik" in birlesik:
        return "Hikvision"
    # Scope adındaki üretici adını kullan, yoksa genel ONVIF
    return (ad.split()[0].capitalize() if ad else "ONVIF")


def ws_discovery_tara(sure=4.0, iptal=None):
    """Ağdaki ONVIF cihazlarını WS-Discovery ile bulur → [{marka, ip, model, ...}]"""
    import select
    import time

    bulunan = {}
    soketler = []
    for yerel in _yerel_ipler():
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
            try:
                s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(yerel))
            except OSError:
                pass
            s.bind((yerel, 0))
            s.setblocking(False)
        except OSError:
            continue
        soketler.append(s)
        for _ in range(2):
            paket = (_PROBE % uuid.uuid4()).encode("utf-8")
            try:
                s.sendto(paket, (WS_DISCOVERY_GRUP, WS_DISCOVERY_PORT))
            except OSError:
                pass
    if not soketler:
        log.warning("ONVIF taramasi icin kullanilabilir ag karti bulunamadi")
        return []
    bitis = time.time() + sure
    while time.time() < bitis:
        if iptal and iptal.is_set():
            break
        hazir, _, _ = select.select(soketler, [], [], 0.3)
        for s in hazir:
            try:
                veri, adres = s.recvfrom(65535)
            except OSError:
                continue
            try:
                bilgi = probe_ayristir(veri, adres)
            except Exception:  # noqa: BLE001
                log.debug("ONVIF yaniti ayristirilamadi: %s", adres, exc_info=True)
                continue
            if bilgi:
                bulunan[bilgi["ip"]] = bilgi
    for s in soketler:
        s.close()
    return list(bulunan.values())


# --------------------------------------------------------------------------- SOAP istemci

_ENVELOPE = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope">'
    '%s<s:Body>%s</s:Body></s:Envelope>')


def _guvenlik_basligi(kadi, sifre):
    if not kadi:
        return ""
    nonce = os.urandom(16)
    created = dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    ozet = base64.b64encode(
        hashlib.sha1(nonce + created.encode("utf-8") + (sifre or "").encode("utf-8")).digest()
    ).decode("ascii")
    return (
        '<s:Header><Security s:mustUnderstand="1"'
        ' xmlns="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd">'
        '<UsernameToken><Username>%s</Username>'
        '<Password Type="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-username-token-'
        'profile-1.0#PasswordDigest">%s</Password>'
        '<Nonce EncodingType="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-soap-message-'
        'security-1.0#Base64Binary">%s</Nonce>'
        '<Created xmlns="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-'
        '1.0.xsd">%s</Created></UsernameToken></Security></s:Header>'
        % (kadi, ozet, base64.b64encode(nonce).decode("ascii"), created))


_DEV = 'xmlns="http://www.onvif.org/ver10/device/wsdl"'
_MED = 'xmlns="http://www.onvif.org/ver10/media/wsdl"'
# ONVIF istekleri (SOAP gövdesi)
_ISTEK = {
    "DeviceInformation": '<GetDeviceInformation %s/>' % _DEV,
    "NetworkInterfaces": '<GetNetworkInterfaces %s/>' % _DEV,
    "NetworkGateway": '<GetNetworkDefaultGateway %s/>' % _DEV,
    "NetworkProtocols": '<GetNetworkProtocols %s/>' % _DEV,
    "Hostname": '<GetHostname %s/>' % _DEV,
    "DNS": '<GetDNS %s/>' % _DEV,
    "NTP": '<GetNTP %s/>' % _DEV,
    "DateTime": '<GetSystemDateAndTime %s/>' % _DEV,
    "Users": '<GetUsers %s/>' % _DEV,
    "Scopes": '<GetScopes %s/>' % _DEV,
    "Capabilities": '<GetCapabilities %s/>' % _DEV,
    "Profiles": '<GetProfiles %s/>' % _MED,
    "VideoSources": '<GetVideoSources %s/>' % _MED,
    "VideoEncoders": '<GetVideoEncoderConfigurations %s/>' % _MED,
}


class OnvifIstemci:
    def __init__(self, ip, port, kadi, sifre, xaddr=""):
        self.ip, self.port, self.kadi, self.sifre = ip, port, kadi, sifre
        self.aygit_url = xaddr or "http://%s:%s/onvif/device_service" % (ip, port)
        taban = re.match(r"(https?://[^/]+)", self.aygit_url)
        self.taban = taban.group(1) if taban else "http://%s:%s" % (ip, port)
        self.medya_url = self.taban + "/onvif/media_service"
        self.oturum = requests.Session()

    def cagir(self, url, istek_adi, zorunlu=True):
        govde = _ISTEK[istek_adi]
        zarf = _ENVELOPE % (_guvenlik_basligi(self.kadi, self.sifre), govde)
        r = self.oturum.post(url, data=zarf.encode("utf-8"),
                             headers={"Content-Type": "application/soap+xml; charset=utf-8"},
                             timeout=12)
        if r.status_code == 401:
            raise PermissionError("Kullanıcı adı veya şifre hatalı")
        if r.status_code >= 400 and ("auth" in r.text.lower() or "NotAuthorized" in r.text):
            raise PermissionError("Kullanıcı adı veya şifre hatalı")
        r.raise_for_status()
        return r.text

    def ham_cek(self, ilerleme=None):
        """ONVIF uçlarını çeker → (ham{ad: xml}, eksik[])"""
        ham, eksik = {}, []
        uclar = [("Sistem", self.aygit_url, "DeviceInformation", True),
                 ("Ag", self.aygit_url, "NetworkInterfaces", True),
                 ("AgGecidi", self.aygit_url, "NetworkGateway", False),
                 ("AgProtokol", self.aygit_url, "NetworkProtocols", False),
                 ("Hostname", self.aygit_url, "Hostname", False),
                 ("DNS", self.aygit_url, "DNS", False),
                 ("NTP", self.aygit_url, "NTP", False),
                 ("TarihSaat", self.aygit_url, "DateTime", False),
                 ("Kullanicilar", self.aygit_url, "Users", False),
                 ("Kapasiteler", self.aygit_url, "Capabilities", False),
                 ("Kameralar", self.medya_url, "Profiles", False),
                 ("VideoKaynak", self.medya_url, "VideoSources", False),
                 ("VideoKodek", self.medya_url, "VideoEncoders", False)]
        for sira, (ad, url, istek, zorunlu) in enumerate(uclar, 1):
            if ilerleme:
                ilerleme(sira, len(uclar), ad)
            try:
                ham[ad] = self.cagir(url, istek, zorunlu)
            except PermissionError:
                raise
            except Exception as hata:  # noqa: BLE001
                if zorunlu:
                    eksik.append("%s alınamadı (%s)" % (ad, type(hata).__name__))
                else:
                    log.info("ONVIF isteğe bağlı bölüm alınamadı: %s (%s)", ad, hata)
        return ham, eksik


def _bul(kok, yol):
    return (kok.findtext(yol) or "").strip() if kok is not None else ""


def onvif_ayristir(ham):
    veri = {"marka": "Milesight"}

    kok = _xml(ham.get("Sistem"))
    marka = _bul(kok, ".//Manufacturer")
    veri["marka"] = "Milesight" if "milesight" in marka.lower() else (marka or "ONVIF")
    veri["sistem"] = [
        ("Üretici", marka),
        ("Model", _bul(kok, ".//Model")),
        ("Yazılım Sürümü", _bul(kok, ".//FirmwareVersion")),
        ("Seri No", _bul(kok, ".//SerialNumber")),
        ("Donanım Kimliği", _bul(kok, ".//HardwareId")),
    ]

    veri["ag"], veri["ag_genel"] = [], []
    gecit = _bul(_xml(ham.get("AgGecidi")), ".//IPv4Address")
    kok = _xml(ham.get("Ag"))
    if kok is not None:
        for sira, arayuz in enumerate(kok.findall(".//NetworkInterfaces"), 1):
            ipv4 = arayuz.find(".//IPv4")
            adres = _bul(ipv4, ".//Address") if ipv4 is not None else ""
            dhcp = _bul(ipv4, ".//DHCP") if ipv4 is not None else ""
            onek = _bul(ipv4, ".//PrefixLength") if ipv4 is not None else ""
            veri["ag"].append({
                "NIC Adı": _bul(arayuz, ".//Name") or ("NIC%d" % sira),
                "IP Adresi": adres,
                "Alt Ağ Maskesi": _onek_maske(onek),
                "Varsayılan Ağ Geçidi": gecit,
                "MAC Adresi": _bul(arayuz, ".//HwAddress"),
                "MTU": _bul(arayuz, ".//MTU"),
                "IP Alma Yöntemi": "DHCP" if dhcp.lower() == "true" else "Statik",
            })
    host = _xml(ham.get("Hostname"))
    dns = _xml(ham.get("DNS"))
    ntp = _xml(ham.get("NTP"))
    prot = _xml(ham.get("AgProtokol"))
    tarih = _xml(ham.get("TarihSaat"))

    def _port(ad):
        if prot is None:
            return ""
        for p in prot.findall(".//NetworkProtocols"):
            if _bul(p, ".//Name").upper() == ad and _bul(p, ".//Enabled").lower() == "true":
                return _bul(p, ".//Port")
        return ""

    saat = ""
    if tarih is not None:
        t = tarih.find(".//UTCDateTime") or tarih.find(".//LocalDateTime")
        if t is not None:
            saat = "%s-%s-%s %s:%s" % (_bul(t, ".//Year"), _bul(t, ".//Month").zfill(2),
                                       _bul(t, ".//Day").zfill(2), _bul(t, ".//Hour").zfill(2),
                                       _bul(t, ".//Minute").zfill(2))
    veri["ag_genel"] = [
        ("Cihaz Adı (Hostname)", _bul(host, ".//Name")),
        ("Varsayılan Ağ Geçidi", gecit),
        ("Tercih Edilen DNS", _bul(dns, ".//DNSManual/IPv4Address")
         or _bul(dns, ".//DNSFromDHCP/IPv4Address")),
        ("NTP Sunucusu", _bul(ntp, ".//NTPManual/IPv4Address") or _bul(ntp, ".//NTPManual/DNSname")
         or _bul(ntp, ".//NTPFromDHCP/IPv4Address")),
        ("HTTP Portu", _port("HTTP")),
        ("HTTPS Portu", _port("HTTPS")),
        ("RTSP Portu", _port("RTSP")),
        ("Cihaz Saati", saat),
    ]

    # Kullanıcılar (yalnızca ad ve yetki; şifre ONVIF'te okunamaz)
    kullanicilar = []
    ku = _xml(ham.get("Kullanicilar"))
    if ku is not None:
        for u in ku.findall(".//User"):
            kullanicilar.append({"Kullanıcı Adı": _bul(u, ".//Username"),
                                 "Yetki": _bul(u, ".//UserLevel")})
    veri["kullanicilar"] = kullanicilar

    kameralar = []
    kok = _xml(ham.get("Kameralar"))
    if kok is not None:
        for sira, profil in enumerate(kok.findall(".//Profiles"), 1):
            kod = profil.find(".//VideoEncoderConfiguration")
            cozunurluk = ""
            if kod is not None:
                g = _bul(kod, ".//Resolution/Width")
                y = _bul(kod, ".//Resolution/Height")
                cozunurluk = ("%sx%s" % (g, y)) if g and y else ""
            kameralar.append({
                "Kanal": profil.get("token", str(sira)),
                "Kamera Adı": _bul(profil, ".//Name"),
                "Kodek": _bul(kod, ".//Encoding") if kod is not None else "",
                "Çözünürlük": cozunurluk,
                "Kare/sn": _bul(kod, ".//RateControl/FrameRateLimit") if kod is not None else "",
                "Bit Hızı (kbps)": _bul(kod, ".//RateControl/BitrateLimit") if kod is not None else "",
            })
    veri["kameralar"] = kameralar
    veri["diskler"] = []
    veri["disk_gruplari"] = []
    veri["raid"] = []
    return veri


def _xml(metin):
    if not metin:
        return None
    try:
        return ET.fromstring(_ns_sil(metin))
    except ET.ParseError:
        return None


def _onek_maske(onek):
    """Prefix uzunluğunu (ör. 24) alt ağ maskesine (255.255.255.0) çevirir."""
    try:
        n = int(onek)
        if not 0 <= n <= 32:
            return ""
        m = (0xFFFFFFFF << (32 - n)) & 0xFFFFFFFF
        return socket.inet_ntoa(struct.pack(">I", m))
    except (TypeError, ValueError):
        return ""


def erisilebilir_mi(ip, port=80):
    """Cihaz ONVIF device_service'e yanıt veriyor mu? (marka tespiti için)"""
    for url in ("http://%s:%s/onvif/device_service" % (ip, port),
                "http://%s/onvif/device_service" % ip):
        try:
            zarf = _ENVELOPE % ("", _ISTEK["DeviceInformation"])
            r = requests.post(url, data=zarf.encode("utf-8"),
                              headers={"Content-Type": "application/soap+xml; charset=utf-8"},
                              timeout=6)
            if r.status_code in (200, 400, 401) and ("onvif" in r.text.lower()
                                                     or "Fault" in r.text or r.status_code == 401):
                return True
        except requests.RequestException:
            continue
    return False
