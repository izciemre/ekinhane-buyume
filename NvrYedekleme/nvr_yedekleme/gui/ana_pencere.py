"""Ana pencere: sol menü + sayfalar."""

import sys

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QApplication, QButtonGroup, QHBoxLayout, QLabel, QMainWindow,
                               QPushButton, QStackedWidget, QStatusBar, QVBoxLayout, QWidget)

from .. import SURUM, UYGULAMA_ADI, yedekleme
from . import ortak, tema
from .ayarlar_sayfasi import AyarlarSayfasi
from .cihazlar_sayfasi import CihazlarSayfasi
from .gecmis_sayfasi import GecmisSayfasi
from .islem_sayfasi import IslemSayfasi
from .otomatik_sayfasi import OtomatikSayfasi

SAYFALAR = [("cihazlar", "Cihazlar", "tarama"), ("islem", "Yedekleme", "islem"),
            ("gecmis", "Yedek Geçmişi", "gecmis"), ("otomatik", "Otomatik Yedek", "otomatik"),
            ("ayarlar", "Ayarlar", "ayarlar")]


class AnaPencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("%s v%s — Dahua & Hikvision" % (UYGULAMA_ADI, SURUM))
        self.setWindowIcon(tema.uygulama_simgesi())
        self.setMinimumSize(1060, 680)
        self.resize(1240, 780)

        merkez = QWidget()
        yatay = QHBoxLayout(merkez)
        yatay.setContentsMargins(0, 0, 0, 0)
        yatay.setSpacing(0)
        self.setCentralWidget(merkez)

        # sol panel
        yan = QWidget()
        yan.setObjectName("yanPanel")
        yan.setFixedWidth(220)
        yd = QVBoxLayout(yan)
        yd.setContentsMargins(14, 18, 14, 14)
        yd.setSpacing(4)
        logo_satir = QHBoxLayout()
        logo = QLabel()
        pm = tema.uygulama_simgesi_pixmap(80)
        pm.setDevicePixelRatio(2.0)
        logo.setPixmap(pm)
        logo_satir.addWidget(logo)
        ad = QVBoxLayout()
        ad.setSpacing(0)
        a1 = QLabel("NVR Yedekleme")
        a1.setObjectName("uygulamaAdi")
        a2 = QLabel("Dahua & Hikvision")
        a2.setObjectName("uygulamaAlt")
        ad.addWidget(a1)
        ad.addWidget(a2)
        logo_satir.addLayout(ad, 1)
        yd.addLayout(logo_satir)
        yd.addSpacing(22)

        self.yigin = QStackedWidget()
        self.cihazlar = CihazlarSayfasi()
        self.islem = IslemSayfasi()
        self.gecmis = GecmisSayfasi()
        self.otomatik = OtomatikSayfasi()
        self.ayarlar = AyarlarSayfasi()
        self.sayfalar = {"cihazlar": self.cihazlar, "islem": self.islem, "gecmis": self.gecmis,
                         "otomatik": self.otomatik, "ayarlar": self.ayarlar}
        self.nav = {}
        grup = QButtonGroup(self)
        grup.setExclusive(True)
        for anahtar, metin, simge_adi in SAYFALAR:
            b = QPushButton("  " + metin)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setIcon(tema.simge(simge_adi, "#C7D2E8", 18))
            b.setIconSize(QSize(18, 18))
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=anahtar: self.sayfa_ac(k))
            grup.addButton(b)
            yd.addWidget(b)
            self.nav[anahtar] = b
            self.yigin.addWidget(self.sayfalar[anahtar])
        yd.addStretch(1)
        alt = QLabel("v%s" % SURUM)
        alt.setObjectName("uygulamaAlt")
        yd.addWidget(alt)
        yatay.addWidget(yan)
        yatay.addWidget(self.yigin, 1)

        self.durum = QStatusBar()
        self.durum.setStyleSheet("QStatusBar{background:white;border-top:1px solid %s;color:%s;}"
                                 % (tema.KENARLIK, tema.METIN_SOLUK))
        self.setStatusBar(self.durum)

        self.cihazlar.yedekleme_istendi.connect(self._yedekle)
        self.islem.bitti.connect(self._yedekleme_bitti)
        self.islem.otomatige_ekle_istendi.connect(self._otomatige_ekle)
        self.sayfa_ac("cihazlar")

    def durum_yaz(self, metin, sure=8000):
        self.durum.showMessage(metin, sure)

    def sayfa_ac(self, anahtar):
        self.nav[anahtar].setChecked(True)
        sayfa = self.sayfalar[anahtar]
        if hasattr(sayfa, "yenile"):
            sayfa.yenile()
        self.yigin.setCurrentWidget(sayfa)

    def _yedekle(self, firma, secimler, mail):
        if self.islem.calisiyor_mu():
            ortak.uyari(self, "Yedekleme sürüyor", "Önceki yedekleme bitmeden yenisi başlatılamaz.")
            self.sayfa_ac("islem")
            return
        self.cihazlar.mesgul(True)
        self.sayfa_ac("islem")
        self.islem.baslat(firma, secimler, mail)
        self.durum_yaz("%d cihaz yedekleniyor..." % len(secimler), 0)

    def _yedekleme_bitti(self):
        self.cihazlar.mesgul(False)
        basarili = sum(1 for s in self.islem.sonuclar.values() if s["basari"])
        self.durum_yaz("Yedekleme bitti: %d/%d cihaz başarılı" % (basarili, len(self.islem.secimler)))
        QApplication.alert(self)

    def _otomatige_ekle(self, firma, secimler):
        yedekleme.otomatik_cihaz_ekle(firma, secimler)
        self.sayfa_ac("otomatik")
        self.durum_yaz("%d cihaz otomatik yedek listesine eklendi. Gün/saat seçip 'Kaydet ve "
                       "Görevi Kur'a basın." % len(secimler), 15000)

    def closeEvent(self, olay):
        if self.islem.calisiyor_mu() and not ortak.soru(
                self, "Yedekleme sürüyor", "Yedekleme devam ediyor. Yine de çıkılsın mı?"):
            olay.ignore()
            return
        olay.accept()


def calistir():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("NVRYedekleme.Masaustu")
        except Exception:  # noqa: BLE001
            pass
    from PySide6.QtCore import Qt as _Qt
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        _Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName(UYGULAMA_ADI)
    app.setWindowIcon(tema.uygulama_simgesi())
    tema.uygula(app)
    pencere = AnaPencere()
    if "--sayfa" in sys.argv:
        i = sys.argv.index("--sayfa")
        if i + 1 < len(sys.argv) and sys.argv[i + 1] in pencere.sayfalar:
            pencere.sayfa_ac(sys.argv[i + 1])
    pencere.show()
    return app.exec()
