"""Test için en basit SMTP sunucusu (şifrelemesiz, AUTH PLAIN/LOGIN). Şifre 'yanlis' ise reddeder."""

import base64
import socketserver
import threading


class _Isleyici(socketserver.StreamRequestHandler):
    def _yaz(self, satir):
        self.wfile.write((satir + "\r\n").encode())

    def handle(self):
        self._yaz("220 sahte ESMTP")
        mesaj = None
        while True:
            satir = self.rfile.readline()
            if not satir:
                return
            komut = satir.decode("utf-8", "replace").strip()
            ust = komut.upper()
            if ust.startswith(("EHLO", "HELO")):
                self._yaz("250-sahte")
                self._yaz("250-AUTH PLAIN LOGIN")
                self._yaz("250 SIZE 52428800")
            elif ust.startswith("AUTH PLAIN"):
                parca = komut.split(" ", 2)
                veri = parca[2] if len(parca) > 2 else None
                if veri is None:
                    self._yaz("334 ")
                    veri = self.rfile.readline().decode().strip()
                _, _kadi, sifre = base64.b64decode(veri).decode().split("\0")
                self._yaz("535 hatali" if sifre == "yanlis" else "235 tamam")
            elif ust.startswith("AUTH LOGIN"):
                self._yaz("334 VXNlcm5hbWU6")
                self.rfile.readline()
                self._yaz("334 UGFzc3dvcmQ6")
                sifre = base64.b64decode(self.rfile.readline().strip()).decode()
                self._yaz("535 hatali" if sifre == "yanlis" else "235 tamam")
            elif ust.startswith("MAIL FROM"):
                mesaj = {"kimden": komut, "kime": [], "veri": b""}
                self._yaz("250 ok")
            elif ust.startswith("RCPT TO"):
                mesaj["kime"].append(komut)
                self._yaz("250 ok")
            elif ust == "DATA":
                self._yaz("354 basla")
                parcalar = []
                while True:
                    s = self.rfile.readline()
                    if s in (b".\r\n", b".\n", b""):
                        break
                    parcalar.append(s[1:] if s.startswith(b"..") else s)
                mesaj["veri"] = b"".join(parcalar)
                self.server.gelenler.append(mesaj)
                self._yaz("250 kuyrukta")
            elif ust in ("RSET", "NOOP"):
                self._yaz("250 ok")
            elif ust == "QUIT":
                self._yaz("221 gule gule")
                return
            else:
                self._yaz("502 bilinmiyor")


def baslat():
    sunucu = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _Isleyici)
    sunucu.daemon_threads = True
    sunucu.gelenler = []
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    return sunucu, sunucu.server_address[1]
