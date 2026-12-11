"""Xiongmai / XMEye / "Sofia" (DVRIP) desteği — ONVIF'i olmayan ucuz/isimsiz DVR-NVR-XVR'lar.

Bu cihazlar TCP 34567 portundan kendi ikili protokolleriyle (DVRIP / NetSurveillance)
konuşur; ONVIF gerektirmez. Protokol açık kaynak MIT/CC0 spesifikasyonlarından temiz
olarak yeniden yazılmıştır (OpenIPC/python-dvr, alexshpilkin/dvrip, crazy3tr/OpenXM-DVR).

Yalnızca OKUMA/yedek amaçlıdır: giriş yapar, cihaz bilgisi + ağ + yapılandırma bölümlerini
çeker. Hiçbir ayarı değiştirmez, hiçbir yıkıcı komut göndermez.
"""

import hashlib
import json
import logging
import socket
import struct

log = logging.getLogger("nvr_yedek")

DVRIP_PORT = 34567
_BASLIK = struct.Struct("<BB2xII2xHI")  # magic, sürüm, oturum, sıra, msgid, uzunluk = 20 bayt

# Yedeklenecek yapılandırma bölümleri (hepsinin ham JSON'u saklanır)
_BOLUMLER = [
    ("SystemInfo", 1020, "SystemInfo"),
    ("StorageInfo", 1020, "StorageInfo"),
    ("Ag_NetCommon", 1042, "NetWork.NetCommon"),
    ("Ag_DHCP", 1042, "NetWork.NetDHCP"),
    ("Ag_DNS", 1042, "NetWork.NetDNS"),
    ("Ag_NTP", 1042, "NetWork.NetNTP"),
    ("Genel", 1042, "General"),
    ("GenelKurulum", 1042, "General.General"),
    ("Konum", 1042, "General.Location"),
    ("Kanallar", 1042, "Digital.NetDigChannel"),
    ("KanalDurum", 1042, "NetWork.ChnStatus"),
    ("KanalAdlari", 1042, "ChannelTitle"),
    ("Kodek", 1042, "Simplify.Encode"),
    ("Kayit", 1042, "Record"),
    ("HareketAlgila", 1042, "Detect.MotionDetect"),
    ("Kullanicilar", 1472, None),        # OPUserManager / kullanıcı listesi
    ("SistemFonksiyon", 1360, "SystemFunction"),
]

BOLUM_ACIKLAMA = {
    "SystemInfo": "Sistem bilgisi", "StorageInfo": "Disk bilgisi", "Ag_NetCommon": "Ağ ayarları",
    "Ag_DHCP": "DHCP", "Ag_DNS": "DNS", "Ag_NTP": "NTP", "Genel": "Genel ayarlar",
    "GenelKurulum": "Genel kurulum", "Konum": "Konum/dil", "Kanallar": "Dijital kanallar",
    "KanalDurum": "Kanal durumu", "KanalAdlari": "Kanal adları", "Kodek": "Kodlama",
    "Kayit": "Kayıt ayarları", "HareketAlgila": "Hareket algılama",
    "Kullanicilar": "Kullanıcılar", "SistemFonksiyon": "Cihaz özellikleri",
}


def sofia_hash(sifre):
    """XM 'Sofia' şifre özeti: MD5 → 8 karakter."""
    d = hashlib.md5((sifre or "").encode("utf-8")).digest()
    abc = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    return "".join(abc[(d[2 * i] + d[2 * i + 1]) % 62] for i in range(8))


def _xm_ip(deger):
    """XM'in onaltılık IP gösterimini ('0x6701A8C0') '192.168.1.103'e çevirir."""
    try:
        if isinstance(deger, str) and deger.lower().startswith("0x"):
            v = int(deger, 16)
        elif isinstance(deger, int):
            v = deger
        else:
            return str(deger or "")
        return ".".join(str(b) for b in reversed(v.to_bytes(4, "big")))
    except (ValueError, OverflowError):
        return str(deger or "")


class XMHatasi(Exception):
    pass


class XMIstemci:
    marka = "Xiongmai"

    def __init__(self, ip, port=DVRIP_PORT, kadi="admin", sifre="", zaman_asimi=8):
        self.ip = ip
        self.port = int(port) if port else DVRIP_PORT
        self.kadi = kadi or "admin"
        self.sifre = sifre or ""
        self.zaman_asimi = zaman_asimi
        self.soket = None
        self.oturum = 0
        self.sira = 0

    # --- düşük seviye ---
    def _gonder(self, msgid, govde):
        veri = json.dumps(govde).encode("utf-8") + b"\x0a\x00" if govde is not None else b""
        paket = _BASLIK.pack(0xFF, 0, self.oturum, self.sira, msgid, len(veri)) + veri
        self.soket.sendall(paket)
        self.sira += 1

    def _al(self):
        baslik = self._tam_oku(20)
        _magic, _s, oturum, _sira, _msgid, uzunluk = _BASLIK.unpack(baslik)
        govde = self._tam_oku(uzunluk) if uzunluk else b""
        if oturum:
            self.oturum = oturum
        metin = govde[:-2] if govde.endswith(b"\x00") else govde
        metin = metin.rstrip(b"\x00").strip()
        if not metin:
            return {}
        try:
            return json.loads(metin.decode("utf-8", "ignore"))
        except ValueError:
            return {"_ham": metin.decode("utf-8", "ignore")}

    def _tam_oku(self, n):
        parcalar = b""
        while len(parcalar) < n:
            p = self.soket.recv(n - len(parcalar))
            if not p:
                raise XMHatasi("bağlantı kapandı")
            parcalar += p
        return parcalar

    def _komut(self, msgid, ad):
        govde = {"Name": ad, "SessionID": "0x%08X" % self.oturum} if ad else \
                {"Name": "", "SessionID": "0x%08X" % self.oturum}
        self._gonder(msgid, govde)
        return self._al()

    # --- genel ---
    def baglan(self):
        self.soket = socket.create_connection((self.ip, self.port), timeout=self.zaman_asimi)
        self.soket.settimeout(self.zaman_asimi)
        self._gonder(1000, {"EncryptType": "MD5", "LoginType": "DVRIP-Web",
                            "UserName": self.kadi, "PassWord": sofia_hash(self.sifre)})
        yanit = self._al()
        ret = yanit.get("Ret")
        if ret in (203, 205, 106, 107):
            raise PermissionError("Kullanıcı adı veya şifre hatalı")
        if ret not in (100, 150):
            raise XMHatasi("giriş reddedildi (kod %s)" % ret)
        sid = yanit.get("SessionID", "0x0")
        self.oturum = int(sid, 16) if isinstance(sid, str) else int(sid)

    def kapat(self):
        try:
            if self.soket:
                self.soket.close()
        except OSError:
            pass

    def ham_cek(self, ilerleme=None):
        """Giriş yapıp yapılandırma bölümlerini çeker → (ham{ad: json_metni}, eksik[])."""
        ham, eksik = {}, []
        try:
            self.baglan()
            toplam = len(_BOLUMLER)
            for sira, (ad, msgid, bolum) in enumerate(_BOLUMLER, 1):
                if ilerleme:
                    ilerleme(sira, toplam, BOLUM_ACIKLAMA.get(ad, ad))
                try:
                    yanit = self._komut(msgid, bolum)
                    if yanit and yanit.get("Ret") not in (106, 107):
                        ham[ad] = json.dumps(yanit, ensure_ascii=False, indent=2)
                except (OSError, XMHatasi) as hata:
                    log.info("XM bölüm alınamadı: %s (%s)", ad, hata)
        finally:
            self.kapat()
        if not ham:
            raise XMHatasi("cihazdan hiçbir bilgi alınamadı")
        return ham, eksik


def _j(ham, ad):
    try:
        return json.loads(ham[ad]) if ad in ham else {}
    except (ValueError, KeyError):
        return {}


def xm_ayristir(ham):
    veri = {"marka": "Xiongmai"}
    sis = _j(ham, "SystemInfo").get("SystemInfo", {})
    veri["sistem"] = [
        ("Model", sis.get("DeviceModel", "")),
        ("Seri No", sis.get("SerialNo", "")),
        ("Yazılım Sürümü", sis.get("SoftWareVersion", "")),
        ("Donanım", sis.get("HardWare", "")),
        ("Üretim Tarihi", sis.get("BuildTime", "")),
        ("Video Kanalı", sis.get("VideoInChannel", "")),
        ("Dijital Kanal", sis.get("DigChannel", "")),
    ]

    nc = _j(ham, "Ag_NetCommon").get("NetWork.NetCommon", {})
    dhcp = _j(ham, "Ag_DHCP").get("NetWork.NetDHCP", [])
    dhcp_acik = "false"
    if isinstance(dhcp, list) and dhcp:
        dhcp_acik = str(dhcp[0].get("Enable", False)).lower()
    elif isinstance(dhcp, dict):
        dhcp_acik = str(dhcp.get("Enable", False)).lower()
    veri["ag"] = [{
        "NIC Adı": "LAN",
        "IP Adresi": _xm_ip(nc.get("HostIP")),
        "Alt Ağ Maskesi": _xm_ip(nc.get("Submask")),
        "Varsayılan Ağ Geçidi": _xm_ip(nc.get("GateWay")),
        "MAC Adresi": nc.get("MAC", ""),
        "IP Alma Yöntemi": "DHCP" if dhcp_acik == "true" else "Statik",
    }] if nc else []
    dns = _j(ham, "Ag_DNS").get("NetWork.NetDNS", {})
    veri["ag_genel"] = [
        ("Cihaz Adı (Hostname)", nc.get("HostName", "")),
        ("HTTP Portu", str(nc.get("HttpPort", "") or "")),
        ("TCP Portu", str(nc.get("TCPPort", "") or "")),
        ("Tercih Edilen DNS", _xm_ip(dns.get("Address")) if dns else ""),
        ("Alternatif DNS", _xm_ip(dns.get("SpareAddress")) if dns else ""),
    ]

    # Kameralar: dijital kanallar (NVR) — her kanalın bağlı cihaz bilgisi
    kameralar = []
    kanallar = _j(ham, "Kanallar").get("Digital.NetDigChannel", [])
    adlar = {}
    kt = _j(ham, "KanalAdlari").get("ChannelTitle", [])
    if isinstance(kt, list):
        adlar = {i + 1: ad for i, ad in enumerate(kt)}
    if isinstance(kanallar, list):
        for i, kanal in enumerate(kanallar, 1):
            bloklar = kanal.get("Channels") or kanal.get("DevInfo") or []
            if isinstance(bloklar, dict):
                bloklar = [bloklar]
            for blok in (bloklar or [{}]):
                adr = blok.get("Ip") or blok.get("Address") or ""
                if not adr and not blok.get("UserName"):
                    continue
                kameralar.append({
                    "Kanal": i,
                    "Kamera Adı": adlar.get(i, ""),
                    "IP Adresi": _xm_ip(adr) if str(adr).lower().startswith("0x") else str(adr),
                    "Port": str(blok.get("Port", "") or ""),
                    "Protokol": blok.get("Protocol", "") or blok.get("ProtocolName", ""),
                    "Kullanıcı Adı": blok.get("UserName", ""),
                    "Etkin": "Evet" if kanal.get("Enable") else "Hayır",
                })
    veri["kameralar"] = kameralar

    # Diskler
    diskler = []
    depo = _j(ham, "StorageInfo").get("StorageInfo", [])
    if isinstance(depo, list):
        for i, grup in enumerate(depo, 1):
            for p in (grup.get("Partition") or []):
                toplam = p.get("TotalSpace", 0)
                kalan = p.get("RemainSpace", 0)
                diskler.append({
                    "No": i,
                    "Durum": "Okuma/Yazma" if not p.get("IsCurrent") else "Aktif",
                    "Toplam Alan": _mb_gb(toplam),
                    "Boş Alan": _mb_gb(kalan),
                    "Dosya Sistemi": p.get("DirName", "") or p.get("LogicSerialNo", ""),
                })
    veri["diskler"] = diskler

    kullanicilar = []
    ku = _j(ham, "Kullanicilar")
    for u in (ku.get("Users") or ku.get("OPUserManager", {}).get("Users") or []):
        if isinstance(u, dict):
            kullanicilar.append({"Kullanıcı Adı": u.get("Name", ""),
                                 "Yetki": ", ".join(u.get("AuthorityList", [])[:3])
                                          + ("…" if len(u.get("AuthorityList", [])) > 3 else "")})
    veri["kullanicilar"] = kullanicilar
    veri["disk_gruplari"] = []
    veri["raid"] = []
    return veri


def _mb_gb(mb):
    """XM genelde MB verir; GB/TB'ye çevirir."""
    try:
        mb = float(mb)
    except (TypeError, ValueError):
        return ""
    if mb <= 0:
        return "0 GB"
    gb = mb / 1024.0
    return "%.2f TB" % (gb / 1024.0) if gb >= 1024 else "%.2f GB" % gb


def erisilebilir_mi(ip, port=DVRIP_PORT):
    """Cihaz DVRIP (34567) konuşuyor mu? (marka tespiti için, şifre gerektirmez)"""
    try:
        s = socket.create_connection((ip, int(port) or DVRIP_PORT), timeout=4)
    except OSError:
        return False
    try:
        # Boş kullanıcıyla giriş denemesi: cihaz DVRIP'se bir DVRIP yanıtı döner
        veri = json.dumps({"EncryptType": "MD5", "LoginType": "DVRIP-Web",
                           "UserName": "admin", "PassWord": sofia_hash("")}).encode() + b"\x0a\x00"
        s.sendall(_BASLIK.pack(0xFF, 0, 0, 0, 1000, len(veri)) + veri)
        baslik = s.recv(20)
        return len(baslik) == 20 and baslik[0] == 0xFF
    except OSError:
        return False
    finally:
        s.close()
