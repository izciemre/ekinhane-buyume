"""Ana pencere: üst sekme çubuğu + sayfalar."""

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow,
                               QPushButton, QSystemTrayIcon, QStackedWidget, QStatusBar, QVBoxLayout, QWidget)

from .. import MARKA, SURUM, UYGULAMA_ADI, baslangic, yedekleme
from . import ortak, tema
from .ayarlar_sayfasi import AyarlarSayfasi
from .cihazlar_sayfasi import CihazlarSayfasi
from .gecmis_sayfasi import GecmisSayfasi
from .islem_sayfasi import IslemSayfasi
from .lokasyonlar_sayfasi import LokasyonlarSayfasi
from .otomatik_sayfasi import OtomatikSayfasi

SAYFALAR = [("cihazlar", "Cihazlar", "tarama"), ("islem", "Yedekleme", "islem"),
            ("gecmis", "Yedek Geçmişi", "gecmis"), ("lokasyonlar", "Lokasyonlar", "klasor"),
            ("otomatik", "Otomatik Yedek", "otomatik"), ("ayarlar", "Ayarlar", "ayarlar")]


class AnaPencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("%s — %s v%s" % (MARKA, UYGULAMA_ADI, SURUM))
        self.setWindowIcon(tema.uygulama_simgesi())
        self.setMinimumSize(980, 600)
        # Ekrana sığacak açılış boyutu (küçük ekran / yüksek ölçeklemede taşmasın)
        ekran = QApplication.primaryScreen().availableGeometry() if QApplication.primaryScreen() else None
        gen, yuk = 1240, 780
        if ekran:
            gen, yuk = min(gen, ekran.width() - 40), min(yuk, ekran.height() - 60)
        self.resize(max(gen, 980), max(yuk, 600))

        merkez = QWidget()
        dikey = QVBoxLayout(merkez)
        dikey.setContentsMargins(0, 0, 0, 0)
        dikey.setSpacing(0)
        self.setCentralWidget(merkez)

        # üst çubuk: logo + marka | sekmeler ................. sürüm
        ust = QWidget()
        ust.setObjectName("ustCubuk")
        ust.setFixedHeight(56)
        ud = QHBoxLayout(ust)
        ud.setContentsMargins(20, 0, 20, 0)
        ud.setSpacing(0)
        logo = QLabel()
        pm = tema.uygulama_simgesi_pixmap(56)
        pm.setDevicePixelRatio(2.0)
        logo.setPixmap(pm)
        ud.addWidget(logo)
        ud.addSpacing(10)
        marka = QLabel(MARKA)
        marka.setObjectName("marka")
        ud.addWidget(marka)
        ud.addSpacing(8)
        ad = QLabel("NVR Yedekleme")
        ad.setObjectName("uygulamaAdi")
        ud.addWidget(ad)
        ud.addSpacing(22)
        ayrac = QFrame()
        ayrac.setObjectName("ayrac")
        ayrac.setFixedSize(1, 22)
        ud.addWidget(ayrac)
        ud.addSpacing(10)

        self.yigin = QStackedWidget()
        self.cihazlar = CihazlarSayfasi()
        self.islem = IslemSayfasi()
        self.gecmis = GecmisSayfasi()
        self.lokasyonlar = LokasyonlarSayfasi()
        self.otomatik = OtomatikSayfasi()
        self.ayarlar = AyarlarSayfasi()
        self.sayfalar = {"cihazlar": self.cihazlar, "islem": self.islem, "gecmis": self.gecmis,
                         "lokasyonlar": self.lokasyonlar, "otomatik": self.otomatik,
                         "ayarlar": self.ayarlar}
        self.nav = {}
        grup = QButtonGroup(self)
        grup.setExclusive(True)
        for anahtar, metin, _simge_adi in SAYFALAR:
            b = QPushButton(metin)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=anahtar: self.sayfa_ac(k))
            grup.addButton(b)
            ud.addWidget(b)
            self.nav[anahtar] = b
            self.yigin.addWidget(self.sayfalar[anahtar])
        ud.addStretch(1)
        alt = QLabel("v%s" % SURUM)
        alt.setToolTip("Dahua & Hikvision kayıt cihazı yedekleme")
        alt.setObjectName("uygulamaAlt")
        ud.addWidget(alt)
        dikey.addWidget(ust)
        dikey.addWidget(self.yigin, 1)

        self.durum = QStatusBar()
        self.setStatusBar(self.durum)

        self.cihazlar.yedekleme_istendi.connect(self._yedekle)
        self.islem.bitti.connect(self._yedekleme_bitti)
        self.islem.otomatige_ekle_istendi.connect(self._otomatige_ekle)
        self.sayfa_ac("cihazlar")

        # sistem tepsisi
        self._cikiliyor = False
        self.tepsi = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            from .tepsi import Tepsi
            self.tepsi = Tepsi(self)

    def durum_yaz(self, metin, sure=8000):
        self.durum.showMessage(metin, sure)

    def sayfa_ac(self, anahtar):
        self.nav[anahtar].setChecked(True)
        sayfa = self.sayfalar[anahtar]
        if hasattr(sayfa, "yenile"):
            sayfa.yenile()
        self.yigin.setCurrentWidget(sayfa)

    def _yedekle(self, firma, secimler, hatirla=True):
        if self.islem.calisiyor_mu():
            ortak.uyari(self, "Yedekleme sürüyor", "Önceki yedekleme bitmeden yenisi başlatılamaz.")
            self.sayfa_ac("islem")
            return
        self.cihazlar.mesgul(True)
        self.sayfa_ac("islem")
        self.islem.baslat(firma, secimler, hatirla)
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

    def tepside_kalsin_mi(self):
        return bool(self.tepsi) and yedekleme.tepsi_ayari().get("kapatinca_tepside", True)

    def tamamen_cik(self):
        """Tepsideki 'Çıkış': programı gerçekten kapatır."""
        self._cikiliyor = True
        if self.close():
            QApplication.quit()
        else:
            self._cikiliyor = False

    def closeEvent(self, olay):
        if not self._cikiliyor and self.tepside_kalsin_mi():
            # X: kapatma, tepsiye gizle (yedekleme sürüyorsa da arkada devam eder)
            olay.ignore()
            self.hide()
            ayar = yedekleme.tepsi_ayari()
            if not ayar.get("bilgi_gosterildi"):
                self.tepsi.bilgi("%s çalışmaya devam ediyor" % UYGULAMA_ADI,
                                 "Program saatin yanındaki simgede. Tamamen kapatmak için simgeye "
                                 "sağ tıklayıp 'Çıkış' seçin.", sayfa=None)
                yedekleme.tepsi_kaydet(bilgi_gosterildi=True)
            return
        if self.islem.calisiyor_mu() and not ortak.soru(
                self, "Yedekleme sürüyor", "Yedekleme devam ediyor. Yine de çıkılsın mı?"):
            olay.ignore()
            return
        olay.accept()
        if self.tepsi:
            self.tepsi.simge.hide()
            QApplication.quit()

    def arka_plan_islerini_durdur(self, sure_ms=4000):
        """Kapanışta çalışan iş parçacıklarına dur de ve kısa süre bekle."""
        from PySide6.QtCore import QThread
        # Açık ping pencereleri: arkada ping.exe süreci kalmasın
        from .ping_penceresi import PingPenceresi
        for pencere in self.findChildren(PingPenceresi):
            pencere.close()
        for sayfa in [self] + list(self.sayfalar.values()):
            for is_parcacigi, isci in list(sayfa.__dict__.get("_isciler", [])):
                isci.iptal.set()
                is_parcacigi.quit()
        for is_parcacigi in self.findChildren(QThread):
            if is_parcacigi.isRunning():
                is_parcacigi.wait(sure_ms)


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
    from . import tepsi
    # Zaten açıksa (ör. tepside) yeni kopya açma, onu öne getir. Yönetici olarak yeniden
    # başlatmada (--sayfa) eski kopya zaten kapanmaktadır; kontrol atlanır.
    if "--sayfa" not in sys.argv and tepsi.calisan_kopyayi_goster():
        return 0
    tema.uygula(app)
    pencere = AnaPencere()
    tek_kopya = tepsi.TekKopyaSunucusu(pencere)
    tek_kopya.goster_istendi.connect(
        lambda: pencere.tepsi.goster() if pencere.tepsi else (pencere.show(), pencere.raise_(),
                                                              pencere.activateWindow()))
    if pencere.tepsi:
        app.setQuitOnLastWindowClosed(False)
    # Windows kapanırken / oturum kapatılırken tepsiye gizlenmeye çalışma, gerçekten kapan
    app.commitDataRequest.connect(lambda _yonetici: setattr(pencere, "_cikiliyor", True))
    if "--sayfa" in sys.argv:
        i = sys.argv.index("--sayfa")
        if i + 1 < len(sys.argv) and sys.argv[i + 1] in pencere.sayfalar:
            pencere.sayfa_ac(sys.argv[i + 1])
    # Windows açılışında (--tepside) yalnızca tepside başla
    if not (baslangic.TEPSI_ARGUMANI in sys.argv and pencere.tepsi):
        pencere.show()
    app.aboutToQuit.connect(pencere.arka_plan_islerini_durdur)
    kod = app.exec()
    # Hâlâ süren bir ağ isteği varsa Qt'nin kapanışta çökmesini önlemek için doğrudan çık.
    import logging
    import os
    logging.shutdown()
    os._exit(kod)
