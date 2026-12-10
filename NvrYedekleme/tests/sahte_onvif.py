"""Test için sahte ONVIF (Milesight) SOAP sunucusu."""
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

YANIT = {
    "GetDeviceInformation": '<tds:GetDeviceInformationResponse xmlns:tds="http://www.onvif.org/ver10/device/wsdl"><tds:Manufacturer>MILESIGHT TECHNOLOGY CO.,LTD</tds:Manufacturer><tds:Model>MS-N5016-UPT</tds:Model><tds:FirmwareVersion>75.9.0.3</tds:FirmwareVersion><tds:SerialNumber>MS1234567890</tds:SerialNumber><tds:HardwareId>V1.0</tds:HardwareId></tds:GetDeviceInformationResponse>',
    "GetNetworkInterfaces": '<tds:GetNetworkInterfacesResponse xmlns:tds="http://www.onvif.org/ver10/device/wsdl" xmlns:tt="http://www.onvif.org/ver10/schema"><tds:NetworkInterfaces token="eth0"><tt:Info><tt:Name>eth0</tt:Name><tt:HwAddress>1c:c3:16:aa:bb:cc</tt:HwAddress><tt:MTU>1500</tt:MTU></tt:Info><tt:IPv4><tt:Config><tt:Manual><tt:Address>10.0.0.135</tt:Address><tt:PrefixLength>24</tt:PrefixLength></tt:Manual><tt:DHCP>false</tt:DHCP></tt:Config></tt:IPv4></tds:NetworkInterfaces></tds:GetNetworkInterfacesResponse>',
    "GetNetworkDefaultGateway": '<tds:GetNetworkDefaultGatewayResponse xmlns:tds="http://www.onvif.org/ver10/device/wsdl" xmlns:tt="http://www.onvif.org/ver10/schema"><tds:NetworkGateway><tt:IPv4Address>10.0.0.1</tt:IPv4Address></tds:NetworkGateway></tds:GetNetworkDefaultGatewayResponse>',
    "GetNetworkProtocols": '<tds:GetNetworkProtocolsResponse xmlns:tds="http://www.onvif.org/ver10/device/wsdl" xmlns:tt="http://www.onvif.org/ver10/schema"><tds:NetworkProtocols><tt:Name>HTTP</tt:Name><tt:Enabled>true</tt:Enabled><tt:Port>80</tt:Port></tds:NetworkProtocols><tds:NetworkProtocols><tt:Name>RTSP</tt:Name><tt:Enabled>true</tt:Enabled><tt:Port>554</tt:Port></tds:NetworkProtocols></tds:GetNetworkProtocolsResponse>',
    "GetHostname": '<tds:GetHostnameResponse xmlns:tds="http://www.onvif.org/ver10/device/wsdl" xmlns:tt="http://www.onvif.org/ver10/schema"><tds:HostnameInformation><tt:Name>NVR-MAGAZA</tt:Name></tds:HostnameInformation></tds:GetHostnameResponse>',
    "GetDNS": '<tds:GetDNSResponse xmlns:tds="http://www.onvif.org/ver10/device/wsdl" xmlns:tt="http://www.onvif.org/ver10/schema"><tds:DNSInformation><tt:DNSManual><tt:IPv4Address>8.8.8.8</tt:IPv4Address></tt:DNSManual></tds:DNSInformation></tds:GetDNSResponse>',
    "GetNTP": '<tds:GetNTPResponse xmlns:tds="http://www.onvif.org/ver10/device/wsdl" xmlns:tt="http://www.onvif.org/ver10/schema"><tds:NTPInformation><tt:NTPManual><tt:IPv4Address>pool.ntp.org</tt:IPv4Address></tt:NTPManual></tds:NTPInformation></tds:GetNTPResponse>',
    "GetSystemDateAndTime": '<tds:GetSystemDateAndTimeResponse xmlns:tds="http://www.onvif.org/ver10/device/wsdl" xmlns:tt="http://www.onvif.org/ver10/schema"><tds:SystemDateAndTime><tt:UTCDateTime><tt:Time><tt:Hour>9</tt:Hour><tt:Minute>5</tt:Minute></tt:Time><tt:Date><tt:Year>2026</tt:Year><tt:Month>12</tt:Month><tt:Day>10</tt:Day></tt:Date></tt:UTCDateTime></tds:SystemDateAndTime></tds:GetSystemDateAndTimeResponse>',
    "GetUsers": '<tds:GetUsersResponse xmlns:tds="http://www.onvif.org/ver10/device/wsdl" xmlns:tt="http://www.onvif.org/ver10/schema"><tds:User><tt:Username>admin</tt:Username><tt:UserLevel>Administrator</tt:UserLevel></tds:User><tds:User><tt:Username>operator</tt:Username><tt:UserLevel>Operator</tt:UserLevel></tds:User></tds:GetUsersResponse>',
    "GetCapabilities": '<tds:GetCapabilitiesResponse xmlns:tds="http://www.onvif.org/ver10/device/wsdl"/>',
    "GetProfiles": '<trt:GetProfilesResponse xmlns:trt="http://www.onvif.org/ver10/media/wsdl" xmlns:tt="http://www.onvif.org/ver10/schema"><trt:Profiles token="Profile_1"><tt:Name>Kanal 1 Ana Akis</tt:Name><tt:VideoEncoderConfiguration><tt:Encoding>H265</tt:Encoding><tt:Resolution><tt:Width>2592</tt:Width><tt:Height>1944</tt:Height></tt:Resolution><tt:RateControl><tt:FrameRateLimit>25</tt:FrameRateLimit><tt:BitrateLimit>4096</tt:BitrateLimit></tt:RateControl></tt:VideoEncoderConfiguration></trt:Profiles><trt:Profiles token="Profile_2"><tt:Name>Kanal 2 Ana Akis</tt:Name><tt:VideoEncoderConfiguration><tt:Encoding>H264</tt:Encoding><tt:Resolution><tt:Width>1920</tt:Width><tt:Height>1080</tt:Height></tt:Resolution><tt:RateControl><tt:FrameRateLimit>20</tt:FrameRateLimit><tt:BitrateLimit>2048</tt:BitrateLimit></tt:RateControl></tt:VideoEncoderConfiguration></trt:Profiles></trt:GetProfilesResponse>',
    "GetVideoSources": '<trt:GetVideoSourcesResponse xmlns:trt="http://www.onvif.org/ver10/media/wsdl"/>',
    "GetVideoEncoderConfigurations": '<trt:GetVideoEncoderConfigurationsResponse xmlns:trt="http://www.onvif.org/ver10/media/wsdl"/>',
}


def _zarf(govde):
    return ('<?xml version="1.0"?><s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope">'
            '<s:Body>%s</s:Body></s:Envelope>' % govde).encode("utf-8")


class _Isleyici(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        uzunluk = int(self.headers.get("Content-Length", 0))
        govde = self.rfile.read(uzunluk).decode("utf-8", "ignore")
        # WS-Security yoksa 401 (gerçek cihaz gibi)
        if "UsernameToken" not in govde:
            self.send_response(401); self.end_headers(); return
        for ad, yanit in YANIT.items():
            if ad in govde:
                veri = _zarf(yanit)
                self.send_response(200)
                self.send_header("Content-Type", "application/soap+xml")
                self.send_header("Content-Length", str(len(veri)))
                self.end_headers()
                self.wfile.write(veri)
                return
        self.send_response(400); self.end_headers()

    def log_message(self, *a):
        pass


def baslat():
    s = ThreadingHTTPServer(("127.0.0.1", 0), _Isleyici)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, s.server_address[1]
