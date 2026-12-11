"""Test için sahte Xiongmai/DVRIP (Sofia) sunucusu."""
import json
import socketserver
import struct
import threading

from nvr_yedekleme.xm import sofia_hash

_B = struct.Struct("<BB2xII2xHI")

SISTEM = {"Ret": 100, "SessionID": "0x00000001", "Name": "SystemInfo", "SystemInfo": {
    "DeviceModel": "XVR5108", "SerialNo": "a166379674a3b447", "SoftWareVersion": "V5.00.R02",
    "HardWare": "HI3521A", "BuildTime": "2023-05-10", "VideoInChannel": 8, "DigChannel": 8}}
NETCOMMON = {"Ret": 100, "Name": "NetWork.NetCommon", "NetWork.NetCommon": {
    "HostIP": "0x6701A8C0", "Submask": "0x00FFFFFF", "GateWay": "0x0101A8C0",
    "MAC": "00:12:16:aa:bb:cc", "HostName": "XVR-MAGAZA", "HttpPort": 80, "TCPPort": 34567}}
DHCP = {"Ret": 100, "Name": "NetWork.NetDHCP", "NetWork.NetDHCP": [{"Enable": False}]}
DNS = {"Ret": 100, "Name": "NetWork.NetDNS", "NetWork.NetDNS": {
    "Address": "0x08080808", "SpareAddress": "0x01010101"}}
STORAGE = {"Ret": 100, "Name": "StorageInfo", "StorageInfo": [{"Partition": [
    {"TotalSpace": 3815447, "RemainSpace": 102400, "IsCurrent": True, "DirName": "/mnt/hdd"}]}]}
KANALLAR = {"Ret": 100, "Name": "Digital.NetDigChannel", "Digital.NetDigChannel": [
    {"Enable": True, "Channels": [{"Ip": "0xC901A8C0", "Port": 34567, "Protocol": "TCP",
                                   "UserName": "admin"}]},
    {"Enable": True, "Channels": [{"Ip": "0xCA01A8C0", "Port": 34567, "Protocol": "ONVIF",
                                   "UserName": "admin"}]}]}
KANALADLARI = {"Ret": 100, "Name": "ChannelTitle", "ChannelTitle": ["Giris", "Kasa"]}
USERS = {"Ret": 100, "Name": "", "Users": [
    {"Name": "admin", "AuthorityList": ["ShutDown", "ChannelTitle", "PlayBack", "Record"]},
    {"Name": "operator", "AuthorityList": ["PlayBack"]}]}

YANIT = {1020: {"SystemInfo": SISTEM, "StorageInfo": STORAGE},
         1042: {"NetWork.NetCommon": NETCOMMON, "NetWork.NetDHCP": DHCP, "NetWork.NetDNS": DNS,
                "Digital.NetDigChannel": KANALLAR, "ChannelTitle": KANALADLARI},
         1472: {None: USERS}}

DOGRU_SIFRE = "Parola1"


class _Isleyici(socketserver.BaseRequestHandler):
    def handle(self):
        oturum = 0
        while True:
            try:
                baslik = self._oku(20)
            except Exception:
                return
            if not baslik:
                return
            _m, _v, _s, _sira, msgid, uzunluk = _B.unpack(baslik)
            govde = self._oku(uzunluk) if uzunluk else b""
            try:
                istek = json.loads(govde[:-2].rstrip(b"\x00").decode("utf-8", "ignore") or "{}")
            except ValueError:
                istek = {}
            if msgid == 1000:
                ok = istek.get("PassWord") == sofia_hash(DOGRU_SIFRE)
                self._yolla(oturum, 1001, {"Ret": 100 if ok else 203,
                                           "SessionID": "0x00000001" if ok else "0x0"})
                if ok:
                    oturum = 1
                continue
            ad = istek.get("Name")
            yanit = YANIT.get(msgid, {}).get(ad if ad else None)
            if yanit:
                self._yolla(oturum, msgid + 1, yanit)
            else:
                self._yolla(oturum, msgid + 1, {"Ret": 101, "Name": ad or ""})

    def _oku(self, n):
        b = b""
        while len(b) < n:
            p = self.request.recv(n - len(b))
            if not p:
                return b
            b += p
        return b

    def _yolla(self, oturum, msgid, govde):
        veri = json.dumps(govde).encode("utf-8") + b"\x0a\x00"
        self.request.sendall(_B.pack(0xFF, 1, oturum, 0, msgid, len(veri)) + veri)


def baslat():
    s = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _Isleyici)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, s.server_address[1]
