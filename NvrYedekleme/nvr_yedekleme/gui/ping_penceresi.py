"""Sürekli ping (ping -t): seçilen cihaza/kameraya pencere kapatılana kadar ping atar.

Her cihaz için ayrı, modsuz pencere açılır; aynı anda birden çok cihaz izlenebilir.
Windows'ta sistemdeki ping.exe '-t' ile çalıştırılır (konsol penceresi açılmadan), çıktısı
canlı gösterilir ve gönderilen / alınan / kayıp / süre istatistikleri tutulur.
"""

import ipaddress
import re
import subprocess
import sys
import threading

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import (QDialog, QFrame, QGridLayout, QHBoxLayout, QInputDialog, QLabel,
                               QPlainTextEdit, QVBoxLayout)

from . import ortak, tema

_SURE = re.compile(r"[=<]\s*([\d]+(?:[.,]\d+)?)\s*ms", re.IGNORECASE)
# Yanıt gelmeyen deneme satırları (Türkçe ve İngilizce Windows, Linux)
_HATA_KELIMELERI = ("timed out", "zaman aşımı", "zaman asimi", "unreachable", "ulaşılamıyor",
                    "ulasilamiyor", "ulaşılamadı", "general failure", "genel hata",
                    "transmit failed", "iletim başarısız", "ttl expired", "ttl süresi")


def satir_cozumle(satir):
    """Bir ping çıktı satırını sınıflandırır: ('ok', ms) / ('hata', None) / (None, None)."""
    kucuk = satir.lower()
    if "ttl=" in kucuk or "ttl =" in kucuk:
        m = _SURE.search(satir)
        return "ok", (float(m.group(1).replace(",", ".")) if m else None)
    if any(k in kucuk for k in _HATA_KELIMELERI):
        return "hata", None
    return None, None


def _ping_komutu(ip):
    if sys.platform == "win32":
        return ["ping", "-t", ip]
    return ["ping", ip]  # Linux/macOS ping zaten sonsuz çalışır


def _cikti_kodlamasi():
    if sys.platform == "win32":
        try:
            import ctypes
            return "cp%d" % ctypes.windll.kernel32.GetOEMCP()
        except Exception:  # noqa: BLE001
            return "cp857"
    return "utf-8"


class _PingCalistirici(QObject):
    """ping sürecini ayrı iş parçacığında okur, her satırı sinyalle gönderir."""

    satir = Signal(str)
    bitti = Signal(str)

    def __init__(self, ip):
        super().__init__()
        self.ip = ip
        self._surec = None
        self._durdu = threading.Event()

    def baslat(self):
        self._durdu.clear()
        threading.Thread(target=self._oku, daemon=True).start()

    def _oku(self):
        bayrak = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW
        try:
            self._surec = subprocess.Popen(
                _ping_komutu(self.ip), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL, creationflags=bayrak)
        except OSError as h:
            self.bitti.emit("ping başlatılamadı: %s" % h)
            return
        kodlama = _cikti_kodlamasi()
        for ham in iter(self._surec.stdout.readline, b""):
            if self._durdu.is_set():
                break
            metin = ham.decode(kodlama, errors="replace").rstrip()
            if metin:
                self.satir.emit(metin)
        self._kapat()
        self.bitti.emit("" if self._durdu.is_set() else "ping sona erdi")

    def durdur(self):
        self._durdu.set()
        self._kapat()

    def _kapat(self):
        s = self._surec
        if s and s.poll() is None:
            try:
                s.terminate()
                s.wait(2)
            except Exception:  # noqa: BLE001
                try:
                    s.kill()
                except Exception:  # noqa: BLE001
                    pass


class PingPenceresi(QDialog):
    def __init__(self, ip, baslik="", ebeveyn=None):
        super().__init__(ebeveyn)
        self.ip = ip
        self.setWindowTitle("Ping — %s%s" % (ip, ("  (%s)" % baslik) if baslik else ""))
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowFlag(Qt.WindowMinMaxButtonsHint, True)
        self.setMinimumSize(620, 460)
        self.resize(720, 540)

        d = QVBoxLayout(self)
        d.setContentsMargins(20, 18, 20, 16)
        d.setSpacing(14)

        # başlık: durum noktası + IP + durum metni
        ust = QHBoxLayout()
        self.nokta = QLabel()
        self.nokta.setFixedSize(12, 12)
        ip_etiket = QLabel(ip)
        ip_etiket.setObjectName("sayfaBaslik")
        ip_etiket.setTextInteractionFlags(Qt.TextSelectableByMouse)
        ust.addWidget(self.nokta)
        ust.addSpacing(6)
        ust.addWidget(ip_etiket)
        if baslik:
            alt = QLabel(baslik)
            alt.setObjectName("soluk")
            ust.addSpacing(8)
            ust.addWidget(alt)
        ust.addStretch(1)
        self.durum = QLabel()
        self.durum.setStyleSheet("font-weight:700;")
        ust.addWidget(self.durum)
        d.addLayout(ust)

        # istatistik şeridi
        serit = QFrame()
        serit.setObjectName("kart")
        izgara = QGridLayout(serit)
        izgara.setContentsMargins(16, 12, 16, 12)
        izgara.setHorizontalSpacing(24)
        izgara.setVerticalSpacing(0)
        self.degerler = {}
        for i, (anahtar, etiket) in enumerate([("gonderilen", "Gönderilen"), ("alinan", "Alınan"),
                                               ("kayip", "Kayıp"), ("son", "Son"),
                                               ("enaz", "En az"), ("ort", "Ortalama"),
                                               ("encok", "En çok")]):
            e = QLabel(etiket)
            e.setObjectName("soluk")
            v = QLabel("—")
            v.setStyleSheet("font-size:14pt;font-weight:700;")
            izgara.addWidget(e, 0, i)
            izgara.addWidget(v, 1, i)
            self.degerler[anahtar] = v
        d.addWidget(serit)

        self.log = QPlainTextEdit()
        self.log.setObjectName("log")
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(5000)
        d.addWidget(self.log, 1)

        alt = QHBoxLayout()
        bilgi = QLabel("Pencere kapatılana kadar sürekli ping atılır (ping -t).")
        bilgi.setObjectName("soluk")
        self.dur_btn = ortak.buton("Durdur", "dur")
        self.dur_btn.clicked.connect(self._dur_devam)
        temizle = ortak.buton("Sıfırla", "yenile")
        temizle.clicked.connect(self._sifirla)
        kapat = ortak.buton("Kapat", tur="birincil")
        kapat.clicked.connect(self.close)
        alt.addWidget(bilgi, 1)
        alt.addWidget(temizle)
        alt.addWidget(self.dur_btn)
        alt.addWidget(kapat)
        d.addLayout(alt)

        self._calistirici = None
        self._sifirla()
        self._baslat()

    # ------------------------------------------------------------------ çalışma
    def _baslat(self):
        self._calistirici = _PingCalistirici(self.ip)
        self._calistirici.satir.connect(self._satir_geldi)
        self._calistirici.bitti.connect(self._bitti)
        self._calistirici.baslat()
        self._calisiyor = True
        self.dur_btn.setText("Durdur")
        self.dur_btn.setIcon(tema.simge("dur", tema.MAVI, 16))
        self._durum_yaz("bekle", "Ping atılıyor...", tema.METIN_SOLUK)

    def _durdur(self):
        if self._calistirici:
            try:
                self._calistirici.satir.disconnect()
                self._calistirici.bitti.disconnect()
            except (RuntimeError, TypeError):
                pass
            self._calistirici.durdur()
            self._calistirici = None
        self._calisiyor = False
        self.dur_btn.setText("Devam Et")
        self.dur_btn.setIcon(tema.simge("yenile", tema.MAVI, 16))
        self._durum_yaz("bekle", "Durduruldu", tema.METIN_SOLUK)

    def _dur_devam(self):
        if self._calisiyor:
            self._durdur()
            self.log.appendPlainText("— durduruldu —")
        else:
            self.log.appendPlainText("— yeniden başlatıldı —")
            self._baslat()

    def _bitti(self, mesaj):
        if mesaj:
            self.log.appendPlainText("— %s —" % mesaj)
        self._calistirici = None
        self._calisiyor = False
        self.dur_btn.setText("Devam Et")
        self._durum_yaz("hata", mesaj or "Durdu", tema.KIRMIZI)

    def _sifirla(self):
        self.gonderilen = self.alinan = self.ardisik_kayip = 0
        self.sureler = []
        self.log.clear()
        self._istatistik_yaz(None)

    # ------------------------------------------------------------------ çıktı
    def _satir_geldi(self, metin):
        self.log.appendPlainText(metin)
        tur, ms = satir_cozumle(metin)
        if tur is None:
            return
        self.gonderilen += 1
        if tur == "ok":
            self.alinan += 1
            self.ardisik_kayip = 0
            if ms is not None:
                self.sureler.append(ms)
                if len(self.sureler) > 100000:
                    self.sureler = self.sureler[-50000:]
            self._durum_yaz("ok", "Yanıt veriyor" + (" · %s ms" % _ms(ms) if ms is not None else ""),
                            tema.YESIL)
        else:
            self.ardisik_kayip += 1
            self._durum_yaz("hata", "Yanıt yok" + (" (%d kez üst üste)" % self.ardisik_kayip
                                                   if self.ardisik_kayip > 1 else ""), tema.KIRMIZI)
        self._istatistik_yaz(ms if tur == "ok" else None)

    def _istatistik_yaz(self, son):
        g = self.degerler
        g["gonderilen"].setText(str(self.gonderilen))
        g["alinan"].setText(str(self.alinan))
        if self.gonderilen:
            kayip = 100.0 * (self.gonderilen - self.alinan) / self.gonderilen
            g["kayip"].setText("%%%.0f" % kayip)
            g["kayip"].setStyleSheet("font-size:14pt;font-weight:700;color:%s;" % (
                tema.YESIL if kayip == 0 else (tema.SARI if kayip < 10 else tema.KIRMIZI)))
        else:
            g["kayip"].setText("—")
            g["kayip"].setStyleSheet("font-size:14pt;font-weight:700;")
        if son is not None:
            g["son"].setText("%s ms" % _ms(son))
        elif not self.gonderilen:
            g["son"].setText("—")
        s = self.sureler
        g["enaz"].setText("%s ms" % _ms(min(s)) if s else "—")
        g["ort"].setText("%s ms" % _ms(sum(s) / len(s)) if s else "—")
        g["encok"].setText("%s ms" % _ms(max(s)) if s else "—")

    def _durum_yaz(self, tur, metin, renk):
        self.durum.setText(metin)
        self.durum.setStyleSheet("font-weight:700;color:%s;" % renk)
        self.nokta.setStyleSheet("background:%s;border-radius:6px;" % (
            renk if tur != "bekle" else tema.KENARLIK_KOYU))

    def closeEvent(self, olay):
        self._durdur()
        super().closeEvent(olay)


def _ms(deger):
    if deger < 1:
        return "<1"
    return ("%.0f" if deger >= 10 or deger == int(deger) else "%.1f") % deger


def ping_ac(ebeveyn, ip=None, baslik=""):
    """Ping penceresini açar. IP verilmezse kullanıcıdan ister."""
    if not ip:
        ip, tamam = QInputDialog.getText(ebeveyn, "Ping at", "IP adresi:")
        ip = (ip or "").strip()
        if not tamam or not ip:
            return None
        try:
            ipaddress.ip_address(ip)
        except ValueError:
            ortak.uyari(ebeveyn, "Geçersiz IP", "'%s' geçerli bir IP adresi değil." % ip)
            return None
    p = PingPenceresi(ip, baslik, ebeveyn)
    p.show()
    p.raise_()
    return p
