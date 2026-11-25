"""Cihazdan ham yapılandırmayı çekme (HTTP Digest) ve ayrıştırma.

Dahua     : CGI (magicBox / configManager / LogicDeviceManager / storageDevice / RAID)
Hikvision : ISAPI (System / ContentMgmt)
"""

import csv
import logging
import re
import xml.etree.ElementTree as ET

import requests
from requests.auth import HTTPDigestAuth

HTTP_ZAMAN_ASIMI = 15
log = logging.getLogger("nvr_yedek")

BOS_SLOT_ADRESI = {"", "0.0.0.0", "192.168.0.0"}

DAHUA_CSV_NOT = (
    "Note: Address refers to IP address, domain name or RTSP address. Port value ranges from 1 to "
    "65535. Single-channel IPC is 1 when remote channel No. is larger than 1; The manufacturers "
    "include:Private,Panasonic,Sony,Hanwha,Axis,Pelco,Arecont,ONVIF,Canon,Custom,Auto Registration,"
    "Hikvision")
DAHUA_CSV_BASLIK = ["IP Address/Registration ID", "Port", "Remote Channel", "CAM NAME",
                    "Manufacturer", "User Name", "Password", "Encryption", "Link Info", "Channel"]

# (bölüm adı, denenecek yollar, zorunlu mu)
DAHUA_UCLAR = [
    ("Sistem_SystemInfo", ["/cgi-bin/magicBox.cgi?action=getSystemInfo"], True),
    ("Sistem_DeviceType", ["/cgi-bin/magicBox.cgi?action=getDeviceType"], False),
    ("Sistem_SerialNo", ["/cgi-bin/magicBox.cgi?action=getSerialNo"], False),
    ("Sistem_SoftwareVersion", ["/cgi-bin/magicBox.cgi?action=getSoftwareVersion"], False),
    ("Sistem_MachineName", ["/cgi-bin/configManager.cgi?action=getConfig&name=General"], False),
    ("Ag_Network", ["/cgi-bin/configManager.cgi?action=getConfig&name=Network"], True),
    ("RemoteDevice", ["/cgi-bin/configManager.cgi?action=getConfig&name=RemoteDevice"], True),
    ("KanalAdlari", ["/cgi-bin/configManager.cgi?action=getConfig&name=ChannelTitle"], False),
    ("KameraDurum", ["/cgi-bin/LogicDeviceManager.cgi?action=getCameraState&uniqueChannels=-1",
                     "/cgi-bin/LogicDeviceManager.cgi?action=getCameraState&channel=-1",
                     "/cgi-bin/LogicDeviceManager.cgi?action=getCameraStateInfo"], False),
    ("KameraDetay", ["/cgi-bin/LogicDeviceManager.cgi?action=getCameraAll"], False),
    ("Diskler", ["/cgi-bin/storageDevice.cgi?action=getDeviceAllInfo"], True),
    ("DiskGrup", ["/cgi-bin/configManager.cgi?action=getConfig&name=StorageGroup"], False),
    ("RAID", ["/cgi-bin/RAID.cgi?action=getRaidInfo",
              "/cgi-bin/configManager.cgi?action=getConfig&name=RAID"], False),
]

HIK_UCLAR = [
    ("Sistem", ["/ISAPI/System/deviceInfo"], True),
    ("Ag", ["/ISAPI/System/Network/interfaces"], True),
    ("Kameralar", ["/ISAPI/ContentMgmt/InputProxy/channels"], True),
    ("KameraDurum", ["/ISAPI/ContentMgmt/InputProxy/channels/status"], False),
    ("Diskler", ["/ISAPI/ContentMgmt/Storage/hdd", "/ISAPI/ContentMgmt/Storage"], True),
    ("RAID", ["/ISAPI/ContentMgmt/Storage/raid/arrays", "/ISAPI/ContentMgmt/Storage/raid"], False),
]

BOLUM_ACIKLAMA = {
    "Sistem_SystemInfo": "Sistem bilgisi", "Sistem_DeviceType": "Cihaz tipi",
    "Sistem_SerialNo": "Seri no", "Sistem_SoftwareVersion": "Yazılım sürümü",
    "Sistem_MachineName": "Cihaz adı", "Ag_Network": "Ağ ayarları", "RemoteDevice": "Ekli kameralar",
    "KanalAdlari": "Kanal adları", "KameraDurum": "Kamera durumları", "KameraDetay": "Kamera detayları",
    "Diskler": "Diskler", "DiskGrup": "Disk grupları", "RAID": "RAID", "Sistem": "Sistem bilgisi",
    "Ag": "Ağ ayarları", "Kameralar": "Ekli kameralar",
}


# --------------------------------------------------------------------------- yardımcılar

def sayiya(deger):
    try:
        return int(float(str(deger).strip()))
    except (TypeError, ValueError):
        return 0


def boyut_yaz(bayt):
    bayt = sayiya(bayt)
    if bayt <= 0:
        return "0 GB"
    tb = bayt / 1099511627776.0
    if tb >= 1:
        return "%.2f TB" % tb
    return "%.2f GB" % (bayt / 1073741824.0)


def evet_hayir(deger):
    d = str(deger).strip().lower()
    if d in ("true", "1", "yes", "on"):
        return "Evet"
    if d in ("false", "0", "no", "off"):
        return "Hayır"
    return str(deger)


# --------------------------------------------------------------------------- toplayıcılar

class _Toplayici:
    marka = ""
    uclar = []

    def __init__(self, ip, port, kadi, sifre):
        self.ip = ip
        self.taban = "http://%s:%s" % (ip, port)
        self.oturum = requests.Session()
        self.oturum.auth = HTTPDigestAuth(kadi, sifre)

    def getir(self, yol):
        r = self.oturum.get(self.taban + yol, timeout=HTTP_ZAMAN_ASIMI)
        if r.status_code == 401:
            raise PermissionError("Kullanıcı adı veya şifre hatalı")
        r.raise_for_status()
        return r.text

    def ham_cek(self, ilerleme=None):
        ham, eksik = {}, []
        for sira, (ad, yollar, zorunlu) in enumerate(self.uclar, 1):
            if ilerleme:
                ilerleme(sira, len(self.uclar), BOLUM_ACIKLAMA.get(ad, ad))
            son_hata = None
            for yol in yollar:
                try:
                    ham[ad] = self.getir(yol)
                    son_hata = None
                    break
                except PermissionError:
                    raise
                except requests.ConnectionError:
                    if not ham:  # ilk istekte bağlantı yoksa diğer uçları beklemeden çık
                        raise
                    son_hata = "bağlantı hatası"
                except requests.RequestException as hata:
                    son_hata = hata
            if son_hata is not None and zorunlu:
                eksik.append("%s alınamadı (%s)" % (BOLUM_ACIKLAMA.get(ad, ad), son_hata))
            elif son_hata is not None:
                log.info("Istege bagli bolum alinamadi: %s (%s)", ad, son_hata)
        self.ek_cek(ham)
        return ham, eksik

    def ek_cek(self, ham):
        pass


class DahuaToplayici(_Toplayici):
    """Cihazdan ham yanıtları çeker. Ayrıştırma dahua_ayristir() içinde yapılır."""
    marka = "Dahua"
    uclar = DAHUA_UCLAR

    def getir(self, yol):
        metin = super().getir(yol)
        if metin.lstrip().lower().startswith("error"):
            raise requests.RequestException("cihaz hata döndürdü: %s" % metin.strip()[:60])
        return metin


class HikToplayici(_Toplayici):
    marka = "Hikvision"
    uclar = HIK_UCLAR

    def ek_cek(self, ham):
        # Kanal listesinde şifre gelmeyen modeller için kanal detaylarını tek tek çek.
        kok = xml_ayrisir(ham.get("Kameralar", ""))
        if kok is None:
            return
        for kanal in kok.findall(".//InputProxyChannel"):
            kid = (kanal.findtext("id") or "").strip()
            if not kid:
                continue
            try:
                ham["KameraDetay_" + kid] = self.getir("/ISAPI/ContentMgmt/InputProxy/channels/" + kid)
            except requests.RequestException:
                pass


# --------------------------------------------------------------------------- Dahua ayrıştırma

def dahua_kv(metin):
    """'anahtar=değer' satırlarını sözlüğe çevirir."""
    sonuc = {}
    for satir in (metin or "").splitlines():
        satir = satir.strip()
        if "=" in satir:
            anahtar, _, deger = satir.partition("=")
            sonuc[anahtar.strip()] = deger.strip()
    return sonuc


def dahua_gruplar(kv, taban):
    """'taban[3].Alan=..' veya 'taban.uuid:xxx_3.Alan=..' anahtarlarını {3: {Alan: ..}} yapar."""
    desen = re.compile(r"^%s(?:\[(\d+)\]|\.uuid:\S*?_(\d+))\.(.+)$" % re.escape(taban))
    gruplar = {}
    for anahtar, deger in kv.items():
        e = desen.match(anahtar)
        if e:
            indeks = int(e.group(1) if e.group(1) is not None else e.group(2))
            gruplar.setdefault(indeks, {})[e.group(3)] = deger
    return gruplar


def alt_gruplar(alanlar, taban):
    desen = re.compile(r"^%s\[(\d+)\]\.(.+)$" % re.escape(taban))
    sonuc = {}
    for anahtar, deger in alanlar.items():
        e = desen.match(anahtar)
        if e:
            sonuc.setdefault(int(e.group(1)), {})[e.group(2)] = deger
    return sonuc


BAGLANTI_METNI = {"connected": "Bağlı", "unconnect": "Bağlı değil", "disconnect": "Bağlı değil",
                  "unknown": "Bilinmiyor", "failed": "Bağlanamadı"}


def dahua_ayristir(ham):
    veri = {"marka": "Dahua"}

    sistem = {}
    for ad in ("Sistem_SystemInfo", "Sistem_DeviceType", "Sistem_SerialNo",
               "Sistem_SoftwareVersion", "Sistem_MachineName"):
        sistem.update(dahua_kv(ham.get(ad, "")))
    veri["sistem"] = [
        ("Model", sistem.get("type", "")),
        ("Cihaz Adı", sistem.get("table.General.MachineName", "")),
        ("Seri No", sistem.get("sn", "") or sistem.get("serialNumber", "")),
        ("Yazılım Sürümü", sistem.get("version", "")),
        ("Donanım Modeli", sistem.get("updateSerial", "")),
        ("İşlemci", sistem.get("processor", "")),
    ]

    ag_kv = dahua_kv(ham.get("Ag_Network", ""))
    kartlar = {}
    for anahtar, deger in ag_kv.items():
        e = re.match(r"^table\.Network\.(eth\d+|bond\d+|wlan\d+)\.(.+)$", anahtar)
        if e:
            kartlar.setdefault(e.group(1), {})[e.group(2)] = deger
    veri["ag"] = []
    sayac = 0
    for kart in sorted(kartlar):
        alanlar = kartlar[kart]
        if kart.startswith("bond") and alanlar.get("Bonding", "false") != "true":
            continue
        sayac += 1
        veri["ag"].append({
            "NIC Adı": "NIC%d (%s)" % (sayac, kart),
            "Ağ Modu": ("Bonding (%s)" % alanlar.get("Mode", "")) if kart.startswith("bond") else "Tek Kart",
            "IP Adresi": alanlar.get("IPAddress", ""),
            "Alt Ağ Maskesi": alanlar.get("SubnetMask", ""),
            "Varsayılan Ağ Geçidi": alanlar.get("DefaultGateway", ""),
            "MAC Adresi": alanlar.get("PhysicalAddress", ""),
            "MTU": alanlar.get("MTU", ""),
            "IP Alma Yöntemi": "DHCP" if alanlar.get("DhcpEnable") == "true" else "Statik",
        })
    varsayilan = ag_kv.get("table.Network.DefaultInterface", "")
    dns_kaynak = kartlar.get(varsayilan) or (list(kartlar.values())[0] if kartlar else {})
    veri["ag_genel"] = [
        ("Ana Kart (Default Card)", varsayilan),
        ("Cihaz Adı (Hostname)", ag_kv.get("table.Network.Hostname", "")),
        ("Tercih Edilen DNS", dns_kaynak.get("DnsServers[0]", "")),
        ("Alternatif DNS", dns_kaynak.get("DnsServers[1]", "")),
        ("DNS Otomatik Al", evet_hayir(dns_kaynak.get("DnsAutoGet", "false"))),
    ]

    kanal_adlari = {}
    for indeks, alanlar in dahua_gruplar(dahua_kv(ham.get("KanalAdlari", "")),
                                         "table.ChannelTitle").items():
        if alanlar.get("Name"):
            kanal_adlari[indeks] = alanlar["Name"]

    durumlar, detaylar = {}, {}
    for indeks, alanlar in dahua_gruplar(dahua_kv(ham.get("KameraDurum", "")), "states").items():
        kanal = sayiya(alanlar.get("channel", indeks))
        durumlar[kanal] = alanlar.get("connectionState", "")
    for indeks, alanlar in dahua_gruplar(dahua_kv(ham.get("KameraDetay", "")), "camera").items():
        detaylar[indeks] = alanlar

    kameralar = []
    for indeks, alanlar in sorted(dahua_gruplar(dahua_kv(ham.get("RemoteDevice", "")),
                                                "table.RemoteDevice").items()):
        adres = alanlar.get("Address", "").strip()
        if adres in BOS_SLOT_ADRESI:
            continue
        detay = detaylar.get(indeks, {})
        durum = durumlar.get(indeks, "")
        protokol = alanlar.get("ProtocolType", "") or alanlar.get("Vendor", "")
        if protokol.lower() == "onvif":
            protokol = "ONVIF"
        port = alanlar.get("Port", "")
        if protokol.lower() in ("private", "") and alanlar.get("HttpPort"):
            port = alanlar["HttpPort"]
        kameralar.append({
            "Kanal": indeks + 1,
            "Kamera Adı": kanal_adlari.get(indeks, "") or alanlar.get("Name", ""),
            "IP Adresi": adres,
            "Port": port,
            "Bağlantı Durumu": BAGLANTI_METNI.get(durum.lower(), durum),
            "Protokol": protokol,
            "Kullanıcı Adı": alanlar.get("UserName", ""),
            "Cihaz Tipi": detay.get("DeviceType", "") or alanlar.get("DeviceType", ""),
            "Seri No": detay.get("SerialNo", "") or alanlar.get("SerialNo", ""),
            "MAC Adresi": alanlar.get("Mac", ""),
            "HTTP Port": alanlar.get("HttpPort", ""),
            "RTSP Port": alanlar.get("RtspPort", ""),
            "Şifreleme": alanlar.get("Encryption", ""),
            "Etkin": evet_hayir(alanlar.get("Enable", "")),
        })
    veri["kameralar"] = kameralar

    diskler = []
    for indeks, alanlar in sorted(dahua_gruplar(dahua_kv(ham.get("Diskler", "")),
                                                "list.info").items()):
        bolumler = alt_gruplar(alanlar, "Detail")
        toplam = sum(sayiya(b.get("TotalBytes")) for b in bolumler.values())
        kullanilan = sum(sayiya(b.get("UsedBytes")) for b in bolumler.values())
        ilk = bolumler.get(min(bolumler), {}) if bolumler else {}
        hatali = any(str(b.get("IsError", "")).lower() == "true" for b in bolumler.values())
        durum = alanlar.get("State", "")
        diskler.append({
            "No": indeks + 1,
            "Disk Adı": (alanlar.get("Name", "") or "").replace("/dev/", ""),
            "Özellik": {"ReadWrite": "Read/Write", "ReadOnly": "Read-Only"}.get(
                ilk.get("Type", ""), ilk.get("Type", "")),
            "Sağlık Durumu": "Hatalı" if hatali else ("Normal" if durum.lower() == "success" else durum),
            "Toplam Alan": boyut_yaz(toplam),
            "Kullanılan": boyut_yaz(kullanilan),
            "Boş Alan": boyut_yaz(toplam - kullanilan),
            "Bölüm Sayısı": len(bolumler),
            "Yol": alanlar.get("Name", ""),
        })
    veri["diskler"] = diskler

    gruplar = []
    for indeks, alanlar in sorted(dahua_gruplar(dahua_kv(ham.get("DiskGrup", "")),
                                                "table.StorageGroup").items()):
        gruplar.append({
            "Grup No": indeks + 1,
            "Grup Adı": alanlar.get("Name", ""),
            "Üzerine Yazma": evet_hayir(alanlar.get("OverWrite", "")),
            "Dosya Saklama Süresi": alanlar.get("FileHoldTime", ""),
        })
    veri["disk_gruplari"] = gruplar

    raid = []
    raid_kv = dahua_kv(ham.get("RAID", ""))
    for indeks, alanlar in sorted(dahua_gruplar(raid_kv, "table.RAID").items()):
        raid.append({"RAID No": indeks + 1, "Ad": alanlar.get("Name", ""),
                     "Seviye": alanlar.get("Level", ""), "Durum": alanlar.get("Status", ""),
                     "Kapasite": boyut_yaz(alanlar.get("TotalSpace", 0))})
    for indeks, alanlar in sorted(dahua_gruplar(raid_kv, "info").items()):
        raid.append({"RAID No": indeks + 1, "Ad": alanlar.get("Name", ""),
                     "Seviye": alanlar.get("Type", "") or alanlar.get("Level", ""),
                     "Durum": alanlar.get("State", "") or alanlar.get("Status", ""),
                     "Kapasite": boyut_yaz(alanlar.get("TotalSpace", 0))})
    veri["raid"] = raid
    return veri


def dahua_csv_yaz(yol, kameralar, sifreler=None):
    """Dahua 'Remote Device' içe aktarma formatında CSV (NVR'a geri yüklenebilir)."""
    def protokol(p):
        return "ONVIF" if p.lower() == "onvif" else p

    def sifreleme(k):
        return "1" if str(k.get("Şifreleme", "")).lower() in ("true", "1") else "0"

    with open(yol, "w", newline="", encoding="utf-8-sig") as dosya:
        yazici = csv.writer(dosya, quoting=csv.QUOTE_ALL)
        yazici.writerow(DAHUA_CSV_BASLIK)
        for k in kameralar:
            yazici.writerow([k["IP Adresi"], k["Port"], k.get("Uzak Kanal", "1"), k["Kamera Adı"],
                             protokol(k.get("Protokol", "")), k.get("Kullanıcı Adı", ""),
                             kamera_sifresi(sifreler, k["IP Adresi"]), sifreleme(k), "1", "1"])
        dosya.write(",,,,,,,,,\r\n")
        dosya.write('"%s"' % DAHUA_CSV_NOT)


def kamera_sifresi(sifreler, ip):
    if not sifreler:
        return ""
    return sifreler.get(ip) or sifreler.get("varsayilan") or ""


# --------------------------------------------------------------------------- Hikvision ayrıştırma

def xml_ayrisir(metin):
    if not metin:
        return None
    try:
        return ET.fromstring(re.sub(r'\sxmlns(:\w+)?="[^"]*"', "", metin))
    except ET.ParseError:
        return None


def xml_deger(oge, yol):
    if oge is None:
        return ""
    alt = oge.find(yol)
    return (alt.text or "").strip() if alt is not None and alt.text else ""


def hik_ayristir(ham):
    veri = {"marka": "Hikvision"}
    kok = xml_ayrisir(ham.get("Sistem", ""))
    veri["sistem"] = [
        ("Model", xml_deger(kok, "model")),
        ("Cihaz Adı", xml_deger(kok, "deviceName")),
        ("Seri No", xml_deger(kok, "serialNumber")),
        ("Yazılım Sürümü", ("%s %s" % (xml_deger(kok, "firmwareVersion"),
                                       xml_deger(kok, "firmwareReleasedDate"))).strip()),
        ("MAC Adresi", xml_deger(kok, "macAddress")),
    ]

    veri["ag"], veri["ag_genel"] = [], []
    kok = xml_ayrisir(ham.get("Ag", ""))
    if kok is not None:
        for sira, arayuz in enumerate(kok.findall(".//NetworkInterface"), 1):
            ipa = arayuz.find("IPAddress")
            if ipa is None:
                continue
            veri["ag"].append({
                "NIC Adı": "NIC%d" % sira,
                "Ağ Modu": "Tek Kart",
                "IP Adresi": xml_deger(ipa, "ipAddress"),
                "Alt Ağ Maskesi": xml_deger(ipa, "subnetMask"),
                "Varsayılan Ağ Geçidi": xml_deger(ipa, "DefaultGateway/ipAddress"),
                "MAC Adresi": xml_deger(arayuz, "Link/MACAddress"),
                "MTU": xml_deger(arayuz, "Link/MTU"),
                "IP Alma Yöntemi": "DHCP" if xml_deger(ipa, "addressingType") == "dynamic" else "Statik",
            })
            if not veri["ag_genel"]:
                veri["ag_genel"] = [
                    ("Tercih Edilen DNS", xml_deger(ipa, "PrimaryDNS/ipAddress")),
                    ("Alternatif DNS", xml_deger(ipa, "SecondaryDNS/ipAddress")),
                ]

    durumlar = {}
    kok = xml_ayrisir(ham.get("KameraDurum", ""))
    if kok is not None:
        for durum in kok.findall(".//InputProxyChannelStatus"):
            durumlar[xml_deger(durum, "id")] = ("Bağlı" if xml_deger(durum, "online") == "true"
                                               else "Bağlı değil")

    kameralar = []
    kok = xml_ayrisir(ham.get("Kameralar", ""))
    if kok is not None:
        for kanal in kok.findall(".//InputProxyChannel"):
            tanim = kanal.find("sourceInputPortDescriptor")
            if tanim is None:
                continue
            kimlik = xml_deger(kanal, "id")
            sifre = xml_deger(tanim, "password")
            if not sifre:
                detay = xml_ayrisir(ham.get("KameraDetay_" + kimlik, ""))
                d_tanim = detay.find(".//sourceInputPortDescriptor") if detay is not None else None
                sifre = xml_deger(d_tanim, "password")
            kameralar.append({
                "Kanal": kimlik,
                "Kamera Adı": xml_deger(kanal, "name"),
                "IP Adresi": xml_deger(tanim, "ipAddress"),
                "Port": xml_deger(tanim, "managePortNo"),
                "Bağlantı Durumu": durumlar.get(kimlik, ""),
                "Protokol": xml_deger(tanim, "proxyProtocol"),
                "Kullanıcı Adı": xml_deger(tanim, "userName"),
                "Şifre": sifre,
                "Cihaz Tipi": xml_deger(tanim, "deviceModel"),
                "Seri No": xml_deger(tanim, "serialNumber"),
                "Uzak Kanal": xml_deger(tanim, "srcInputPort"),
            })
    veri["kameralar"] = kameralar

    diskler = []
    kok = xml_ayrisir(ham.get("Diskler", ""))
    if kok is not None:
        for sira, disk in enumerate(kok.findall(".//hdd"), 1):
            kapasite = sayiya(xml_deger(disk, "capacity")) * 1024 * 1024
            bos = sayiya(xml_deger(disk, "freeSpace")) * 1024 * 1024
            diskler.append({
                "No": xml_deger(disk, "id") or sira,
                "Disk Adı": xml_deger(disk, "hddName"),
                "Özellik": xml_deger(disk, "property") or xml_deger(disk, "hddType"),
                "Sağlık Durumu": xml_deger(disk, "status"),
                "Toplam Alan": boyut_yaz(kapasite),
                "Kullanılan": boyut_yaz(kapasite - bos),
                "Boş Alan": boyut_yaz(bos),
                "Yol": xml_deger(disk, "hddPath"),
            })
    veri["diskler"] = diskler

    raid = []
    kok = xml_ayrisir(ham.get("RAID", ""))
    if kok is not None:
        for dizi in kok.findall(".//Array") + kok.findall(".//raidArray"):
            raid.append({
                "RAID No": xml_deger(dizi, "id"),
                "Ad": xml_deger(dizi, "name"),
                "Seviye": xml_deger(dizi, "raidType") or xml_deger(dizi, "raidLevel"),
                "Durum": xml_deger(dizi, "status"),
                "Kapasite": boyut_yaz(sayiya(xml_deger(dizi, "capacity")) * 1024 * 1024),
            })
    veri["raid"] = raid
    veri["disk_gruplari"] = []
    return veri
