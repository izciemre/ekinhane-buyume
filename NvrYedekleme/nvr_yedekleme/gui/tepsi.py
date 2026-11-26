"""Sistem tepsisi (saatin yanındaki bildirim alanı) simgesi, tek kopya kontrolü.

- Pencere kapatılınca program tepside çalışmaya devam eder (Ayarlar'dan kapatılabilir).
- Zamanlanmış görev (SYSTEM) otomatik yedeği bitirince son_otomatik.json yazar; tepsi bunu
  izleyip kullanıcıya Windows bildirimi gösterir.
- Program ikinci kez açılırsa yeni kopya başlamaz; tepsideki pencere öne gelir.
"""

import datetime as dt
import getpass
import os

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from .. import MARKA, UYGULAMA_ADI, yedekleme, yollar
from . import isciler, tema

IZLEME_ARALIGI_MS = 30 * 1000


def _sunucu_adi():
    try:
        kullanici = getpass.getuser()
    except Exception:  # noqa: BLE001
        kullanici = "kullanici"
    return "TISE_NVR_Yedekleme_%s" % "".join(ch for ch in kullanici if ch.isalnum())


def calisan_kopyayi_goster():
    """Başka bir kopya açıksa ona 'göster' der ve True döner."""
    soket = QLocalSocket()
    soket.connectToServer(_sunucu_adi())
    if not soket.waitForConnected(400):
        return False
    soket.write(b"goster")
    soket.flush()
    soket.waitForBytesWritten(400)
    soket.disconnectFromServer()
    return True


class TekKopyaSunucusu(QObject):
    goster_istendi = Signal()

    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self.sunucu = QLocalServer(self)
        if not self.sunucu.listen(_sunucu_adi()):
            QLocalServer.removeServer(_sunucu_adi())  # çökmüş eski kopyadan kalan ad
            self.sunucu.listen(_sunucu_adi())
        self.sunucu.newConnection.connect(self._baglanti)

    def _baglanti(self):
        soket = self.sunucu.nextPendingConnection()
        if soket:
            soket.readyRead.connect(lambda s=soket: (s.readAll(), self.goster_istendi.emit()))
            soket.disconnected.connect(soket.deleteLater)


class Tepsi(QObject):
    def __init__(self, pencere):
        super().__init__(pencere)
        self.pencere = pencere
        self.simge = QSystemTrayIcon(tema.uygulama_simgesi(), self)
        self.menu = QMenu()
        self.ac_eylem = self.menu.addAction("%s %s'yi aç" % (MARKA, UYGULAMA_ADI), self.goster)
        f = self.ac_eylem.font()
        f.setBold(True)
        self.ac_eylem.setFont(f)
        self.menu.addSeparator()
        self.son_eylem = self.menu.addAction("")
        self.son_eylem.setEnabled(False)
        self.sonraki_eylem = self.menu.addAction("")
        self.sonraki_eylem.setEnabled(False)
        self.menu.addSeparator()
        self.calistir_eylem = self.menu.addAction(tema.simge("yedek", tema.MAVI, 16),
                                                  "Otomatik yedeği şimdi al", self.simdi_yedekle)
        self.menu.addAction(tema.simge("gecmis", tema.MAVI, 16), "Yedek geçmişi",
                            lambda: self.goster("gecmis"))
        self.menu.addAction(tema.simge("klasor", tema.MAVI, 16), "Yedek klasörünü aç",
                            lambda: os.startfile(yollar.veri_klasoru())
                            if hasattr(os, "startfile") else None)
        self.menu.addSeparator()
        self.menu.addAction("Çıkış", self.pencere.tamamen_cik)
        self.menu.aboutToShow.connect(self._menu_guncelle)
        self.simge.setContextMenu(self.menu)
        self.simge.activated.connect(self._tiklandi)
        self.simge.messageClicked.connect(lambda: self.goster(self._mesaj_sayfasi))
        self._mesaj_sayfasi = "gecmis"
        self._son_zaman = (yedekleme.son_otomatik_oku() or {}).get("zaman")
        self._calisiyor = False
        self._ipucu_guncelle()
        self.simge.show()

        self.zamanlayici = QTimer(self)
        self.zamanlayici.timeout.connect(self._otomatik_izle)
        self.zamanlayici.start(IZLEME_ARALIGI_MS)
        # Gönderilemeyip bekleyen mailler (internet yoktu vb.) yarım saatte bir tekrar denenir
        self.kuyruk_zamanlayici = QTimer(self)
        self.kuyruk_zamanlayici.timeout.connect(self._mail_kuyrugu)
        self.kuyruk_zamanlayici.start(30 * 60 * 1000)
        QTimer.singleShot(60 * 1000, self._mail_kuyrugu)

    def _mail_kuyrugu(self):
        from .. import mail_gonder
        if mail_gonder.kuyruk_sayisi() and mail_gonder.ayar().get("acik"):
            isciler.baslat(self, isciler.FonksiyonIscisi(mail_gonder.kuyrugu_gonder))

    # ------------------------------------------------------------------ pencere
    def goster(self, sayfa=None):
        p = self.pencere
        if sayfa in p.sayfalar:
            p.sayfa_ac(sayfa)
        p.showNormal() if p.isMinimized() else p.show()
        p.raise_()
        p.activateWindow()

    def _tiklandi(self, neden):
        if neden in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.goster()

    def bilgi(self, baslik, metin, tur="bilgi", sayfa="gecmis", sure=8000):
        self._mesaj_sayfasi = sayfa
        ikon = {"bilgi": QSystemTrayIcon.Information, "uyari": QSystemTrayIcon.Warning,
                "hata": QSystemTrayIcon.Critical}[tur]
        self.simge.showMessage(baslik, metin, ikon, sure)

    # ------------------------------------------------------------------ durum
    def _son_metni(self):
        son = yedekleme.son_otomatik_oku()
        if not son:
            return "Son otomatik yedek: henüz yok"
        try:
            zaman = dt.datetime.fromisoformat(son["zaman"]).strftime("%d.%m.%Y %H:%M")
        except (KeyError, ValueError):
            zaman = "?"
        return "Son otomatik yedek: %s (%d/%d)" % (zaman, son.get("basarili", 0),
                                                   son.get("toplam", 0))

    def _sonraki_metni(self):
        oto = yedekleme.otomatik_ayar()
        if not oto.get("cihazlar"):
            return "Otomatik yedek ayarlanmamış"
        return "Plan: her ayın %s. günü %s (%d cihaz)" % (oto.get("gun", "?"), oto.get("saat", "?"),
                                                         len(oto.get("cihazlar", [])))

    def _ipucu_guncelle(self):
        self.simge.setToolTip("%s %s\n%s\n%s" % (MARKA, UYGULAMA_ADI, self._son_metni(),
                                                 self._sonraki_metni()))

    def _menu_guncelle(self):
        self.son_eylem.setText(self._son_metni())
        self.sonraki_eylem.setText(self._sonraki_metni())
        self.calistir_eylem.setEnabled(not self._calisiyor
                                       and bool(yedekleme.otomatik_ayar().get("cihazlar")))
        self.calistir_eylem.setText("Otomatik yedek alınıyor..." if self._calisiyor
                                    else "Otomatik yedeği şimdi al")

    # ------------------------------------------------------------------ otomatik yedek
    def simdi_yedekle(self):
        if self._calisiyor:
            return
        self._calisiyor = True
        n = len(yedekleme.otomatik_ayar().get("cihazlar", []))
        self.bilgi("Otomatik yedek başladı", "%d cihaz yedekleniyor..." % n, sure=4000)
        isci = isciler.FonksiyonIscisi(yedekleme.otomatik_calis)
        isci.bitti.connect(lambda _s: self._yedek_bitti())
        isci.hata.connect(lambda h: (self._yedek_bitti(),
                                     self.bilgi("Otomatik yedek hatası", h, "hata")))
        isciler.baslat(self, isci)

    def _yedek_bitti(self):
        self._calisiyor = False
        self._otomatik_izle()

    def _otomatik_izle(self):
        """Zamanlanmış görevin (veya tepsinin) bitirdiği yedeği yakalayıp bildirir."""
        son = yedekleme.son_otomatik_oku()
        self._ipucu_guncelle()
        if not son or son.get("zaman") == self._son_zaman:
            return
        self._son_zaman = son.get("zaman")
        toplam, basarili = son.get("toplam", 0), son.get("basarili", 0)
        firma = son.get("firma") or ""
        if toplam and basarili == toplam:
            self.bilgi("Otomatik yedek tamamlandı",
                       "%s%d/%d cihaz başarıyla yedeklendi." % (firma + ": " if firma else "",
                                                                basarili, toplam))
        else:
            hatalar = "\n".join(son.get("hatalar", [])[:3])
            self.bilgi("Otomatik yedekte sorun var",
                       "%d/%d cihaz başarılı.\n%s" % (basarili, toplam, hatalar),
                       "uyari" if basarili else "hata")
        if hasattr(self.pencere.sayfalar.get("gecmis"), "yenile") and self.pencere.isVisible():
            self.pencere.sayfalar["gecmis"].yenile()
