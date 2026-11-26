"""Test için sahte Dahua ve Hikvision HTTP sunucusu (gerçek cihaz yanıt formatlarında)."""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DAHUA = {
    "/cgi-bin/magicBox.cgi?action=getSystemInfo": "deviceType=DHI-NVR5216-16P-4KS2E\nprocessor=ST7108\nserialNumber=6J0A1B2PAZ12345\nupdateSerial=NVR5216-16P-4KS2E\n",
    "/cgi-bin/magicBox.cgi?action=getDeviceType": "type=DHI-NVR5216-16P-4KS2E\n",
    "/cgi-bin/magicBox.cgi?action=getSerialNo": "sn=6J0A1B2PAZ12345\n",
    "/cgi-bin/magicBox.cgi?action=getSoftwareVersion": "version=4.001.0000000.3,build:2023-05-10\n",
    "/cgi-bin/configManager.cgi?action=getConfig&name=General": "table.General.MachineName=MAGAZA-NVR\n",
    "/cgi-bin/configManager.cgi?action=getConfig&name=Network": (
        "table.Network.DefaultInterface=eth0\ntable.Network.Hostname=NVR01\n"
        "table.Network.eth0.IPAddress=192.168.1.108\ntable.Network.eth0.SubnetMask=255.255.255.0\n"
        "table.Network.eth0.DefaultGateway=192.168.1.1\ntable.Network.eth0.PhysicalAddress=3c:ef:8c:11:22:33\n"
        "table.Network.eth0.MTU=1500\ntable.Network.eth0.DhcpEnable=false\n"
        "table.Network.eth0.DnsServers[0]=8.8.8.8\ntable.Network.eth0.DnsServers[1]=1.1.1.1\n"
        "table.Network.eth0.DnsAutoGet=false\n"),
    "/cgi-bin/configManager.cgi?action=getConfig&name=RemoteDevice": "".join(
        "table.RemoteDevice.uuid:System_CONFIG_NETCAMERA_INFO_%d.Address=%s\n"
        "table.RemoteDevice.uuid:System_CONFIG_NETCAMERA_INFO_%d.Port=37777\n"
        "table.RemoteDevice.uuid:System_CONFIG_NETCAMERA_INFO_%d.ProtocolType=Private\n"
        "table.RemoteDevice.uuid:System_CONFIG_NETCAMERA_INFO_%d.HttpPort=80\n"
        "table.RemoteDevice.uuid:System_CONFIG_NETCAMERA_INFO_%d.UserName=admin\n"
        "table.RemoteDevice.uuid:System_CONFIG_NETCAMERA_INFO_%d.Enable=true\n"
        % (i, ip, i, i, i, i, i) for i, ip in enumerate(
            ["192.168.1.201", "192.168.1.202", "192.168.1.203", "0.0.0.0"])),
    "/cgi-bin/configManager.cgi?action=getConfig&name=ChannelTitle": "table.ChannelTitle[0].Name=Giris\ntable.ChannelTitle[1].Name=Kasa\ntable.ChannelTitle[2].Name=Depo\n",
    "/cgi-bin/LogicDeviceManager.cgi?action=getCameraState&uniqueChannels=-1": "states[0].channel=0\nstates[0].connectionState=Connected\nstates[1].channel=1\nstates[1].connectionState=Connected\nstates[2].channel=2\nstates[2].connectionState=Unconnect\n",
    "/cgi-bin/LogicDeviceManager.cgi?action=getCameraAll": "camera[0].DeviceType=IPC-HFW2431S\ncamera[0].SerialNo=AB12\n",
    "/cgi-bin/storageDevice.cgi?action=getDeviceAllInfo": (
        "list.info[0].Name=/dev/sda\nlist.info[0].State=Success\n"
        "list.info[0].Detail[0].TotalBytes=4000787030016\nlist.info[0].Detail[0].UsedBytes=3800000000000\n"
        "list.info[0].Detail[0].Type=ReadWrite\nlist.info[0].Detail[0].IsError=false\n"),
    "/cgi-bin/configManager.cgi?action=getConfig&name=StorageGroup": "table.StorageGroup[0].Name=Group1\ntable.StorageGroup[0].OverWrite=true\ntable.StorageGroup[0].FileHoldTime=30\n",
}

HIK = {
    "/ISAPI/System/deviceInfo": '<?xml version="1.0"?><DeviceInfo xmlns="http://www.hikvision.com/ver20/XMLSchema"><deviceName>Ofis NVR</deviceName><model>DS-7608NI-K2</model><serialNumber>DS-7608NI-K20820201234</serialNumber><macAddress>c0:56:e3:aa:bb:cc</macAddress><firmwareVersion>V4.30.085</firmwareVersion><firmwareReleasedDate>build 210507</firmwareReleasedDate></DeviceInfo>',
    "/ISAPI/System/Network/interfaces": '<NetworkInterfaceList xmlns="http://www.hikvision.com/ver20/XMLSchema"><NetworkInterface><id>1</id><IPAddress><ipVersion>v4</ipVersion><addressingType>static</addressingType><ipAddress>192.168.1.64</ipAddress><subnetMask>255.255.255.0</subnetMask><DefaultGateway><ipAddress>192.168.1.1</ipAddress></DefaultGateway><PrimaryDNS><ipAddress>8.8.8.8</ipAddress></PrimaryDNS><SecondaryDNS><ipAddress>8.8.4.4</ipAddress></SecondaryDNS></IPAddress><Link><MACAddress>c0:56:e3:aa:bb:cc</MACAddress><MTU>1500</MTU></Link></NetworkInterface></NetworkInterfaceList>',
    "/ISAPI/ContentMgmt/InputProxy/channels": '<InputProxyChannelList xmlns="http://www.hikvision.com/ver20/XMLSchema"><InputProxyChannel><id>1</id><name>Kapi</name><sourceInputPortDescriptor><proxyProtocol>HIKVISION</proxyProtocol><ipAddress>192.168.1.65</ipAddress><managePortNo>8000</managePortNo><srcInputPort>1</srcInputPort><userName>admin</userName><deviceModel>DS-2CD1043G0-I</deviceModel><serialNumber>X1</serialNumber></sourceInputPortDescriptor></InputProxyChannel></InputProxyChannelList>',
    "/ISAPI/ContentMgmt/InputProxy/channels/1": '<InputProxyChannel><id>1</id><sourceInputPortDescriptor><password>kamSifre1</password></sourceInputPortDescriptor></InputProxyChannel>',
    "/ISAPI/ContentMgmt/InputProxy/channels/status": '<InputProxyChannelStatusList><InputProxyChannelStatus><id>1</id><online>true</online></InputProxyChannelStatus></InputProxyChannelStatusList>',
    "/ISAPI/ContentMgmt/Storage/hdd": '<hddList><hdd><id>1</id><hddName>hdd1</hddName><hddPath></hddPath><hddType>SATA</hddType><status>ok</status><capacity>3815447</capacity><freeSpace>0</freeSpace><property>RW</property></hdd></hddList>',
}


class _Isleyici(BaseHTTPRequestHandler):
    tablo = {}
    istekler = []  # (yöntem, yol, gövde) — IP değiştirme testleri için

    def _yaz(self, metin):
        veri = metin.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Length", str(len(veri)))
        self.end_headers()
        self.wfile.write(veri)

    def do_PUT(self):  # noqa: N802
        govde = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.istekler.append(("PUT", self.path, govde))
        self._yaz('<ResponseStatus><statusCode>1</statusCode><statusString>OK</statusString>'
                  '</ResponseStatus>')

    def do_GET(self):  # noqa: N802
        if "action=setConfig" in self.path:
            self.istekler.append(("GET", self.path, b""))
            self._yaz("OK\r\n")
            return
        govde = self.tablo.get(self.path)
        if govde is None:
            self.send_response(404); self.end_headers(); return
        veri = govde.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Length", str(len(veri)))
        self.end_headers()
        self.wfile.write(veri)

    def log_message(self, *a):
        pass


def baslat(marka):
    sinif = type("I", (_Isleyici,), {"tablo": DAHUA if marka == "Dahua" else HIK, "istekler": []})
    sunucu = ThreadingHTTPServer(("127.0.0.1", 0), sinif)
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    sunucu.istekler = sinif.istekler
    return sunucu, sunucu.server_address[1]
