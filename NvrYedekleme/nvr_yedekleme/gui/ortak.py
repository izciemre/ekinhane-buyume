"""Ortak arayüz parçaları."""

import os

from PySide6.QtCore import QEvent, QObject, QSize, Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QStyledItemDelegate, QVBoxLayout, QWidget)

from . import tema


def kart(baslik=None, alt=None):
    cerceve = QFrame()
    cerceve.setObjectName("kart")
    duzen = QVBoxLayout(cerceve)
    duzen.setContentsMargins(18, 16, 18, 16)
    duzen.setSpacing(10)
    if baslik:
        b = QLabel(baslik)
        b.setObjectName("kartBaslik")
        duzen.addWidget(b)
    if alt:
        a = QLabel(alt)
        a.setObjectName("soluk")
        a.setWordWrap(True)
        duzen.addWidget(a)
    return cerceve, duzen


def sayfa_iskeleti(baslik, alt):
    sayfa = QWidget()
    sayfa.setObjectName("icerik")
    duzen = QVBoxLayout(sayfa)
    duzen.setContentsMargins(32, 28, 32, 24)
    duzen.setSpacing(16)
    b = QLabel(baslik)
    b.setObjectName("sayfaBaslik")
    a = QLabel(alt)
    a.setObjectName("sayfaAlt")
    a.setWordWrap(True)
    ust = QVBoxLayout()
    ust.setSpacing(4)
    cizgi = QFrame()
    cizgi.setObjectName("baslikCizgi")
    cizgi.setFixedSize(24, 3)
    ust.addWidget(cizgi)
    ust.addSpacing(6)
    ust.addWidget(b)
    ust.addWidget(a)
    duzen.addLayout(ust)
    return sayfa, duzen


def buton(metin, simge_adi=None, tur=None, ipucu=None):
    b = QPushButton(metin)
    if tur:
        b.setObjectName(tur)
    if simge_adi:
        renk = "#FFFFFF" if tur == "birincil" else (tema.KIRMIZI if tur == "tehlike" else tema.MAVI)
        b.setIcon(tema.simge(simge_adi, renk, 16))
        b.setIconSize(QSize(16, 16))
    if ipucu:
        b.setToolTip(ipucu)
    b.setCursor(Qt.PointingHandCursor)
    return b


class Banner(QFrame):
    """Sarı (uyarı) / kırmızı (hata) / yeşil (tamam) bilgi şeridi, isteğe bağlı buton."""

    def __init__(self, metin="", tur="uyari", buton_metni=None):
        super().__init__()
        self.setObjectName({"uyari": "banner", "hata": "bannerHata", "ok": "bannerOk"}[tur])
        d = QHBoxLayout(self)
        d.setContentsMargins(14, 10, 14, 10)
        self.etiket = QLabel(metin)
        self.etiket.setWordWrap(True)
        d.addWidget(self.etiket, 1)
        self.buton = None
        if buton_metni:
            self.buton = buton(buton_metni)
            d.addWidget(self.buton)

    def tur_ayarla(self, tur):
        self.setObjectName({"uyari": "banner", "hata": "bannerHata", "ok": "bannerOk"}[tur])
        self.style().unpolish(self)
        self.style().polish(self)


def rozet(metin, renk, zemin):
    e = QLabel(metin)
    e.setAlignment(Qt.AlignCenter)
    e.setStyleSheet("background:%s;color:%s;border-radius:9px;padding:2px 9px;font-weight:700;"
                    "font-size:9pt;" % (zemin, renk))
    return e


def sifre_kutusu(yer_tutucu=""):
    k = QLineEdit()
    k.setEchoMode(QLineEdit.Password)
    k.setPlaceholderText(yer_tutucu)
    eylem = k.addAction(tema.simge("goz", tema.METIN_SOLUK, 16), QLineEdit.TrailingPosition)
    eylem.setToolTip("Göster / gizle")
    eylem.triggered.connect(lambda: k.setEchoMode(
        QLineEdit.Normal if k.echoMode() == QLineEdit.Password else QLineEdit.Password))
    return k


class YerTutucuDelegesi(QStyledItemDelegate):
    """Boş hücrede gri yer tutucu metin gösterir (ör. 'ortak')."""

    def __init__(self, ebeveyn=None, yer_tutucu="ortak"):
        super().__init__(ebeveyn)
        self.yer_tutucu = yer_tutucu

    def displayText(self, deger, yerel):
        return super().displayText(deger, yerel) if deger else self.yer_tutucu

    def initStyleOption(self, secenek, indeks):
        super().initStyleOption(secenek, indeks)
        if not indeks.data():
            secenek.palette.setColor(secenek.palette.ColorRole.Text, QColor("#94A3B8"))
            secenek.font.setItalic(True)


class SifreDelegesi(YerTutucuDelegesi):
    """Tabloda şifreyi ••• olarak gösterir, düzenlerken gizli kutu açar."""

    def displayText(self, deger, _yerel):
        return "•" * min(len(str(deger)), 10) if deger else self.yer_tutucu

    def createEditor(self, ebeveyn, _secenek, _indeks):
        k = QLineEdit(ebeveyn)
        k.setEchoMode(QLineEdit.Password)
        return k


def dosya_ac(yol):
    if yol and os.path.exists(yol):
        QDesktopServices.openUrl(QUrl.fromLocalFile(yol))
        return True
    return False


def bilgi(ebeveyn, baslik, metin):
    QMessageBox.information(ebeveyn, baslik, metin)


def uyari(ebeveyn, baslik, metin):
    QMessageBox.warning(ebeveyn, baslik, metin)


def soru(ebeveyn, baslik, metin):
    return QMessageBox.question(ebeveyn, baslik, metin,
                                QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes


def boyut_metni(bayt):
    for birim in ("B", "KB", "MB", "GB"):
        if bayt < 1024 or birim == "GB":
            return ("%.0f %s" if birim in ("B", "KB") else "%.1f %s") % (bayt, birim)
        bayt /= 1024.0
    return ""


class EsnekSutunlar(QObject):
    """Esnek sütunlar kalan genişliği paylaşır ama asla en küçük genişliğin altına inmez.

    Ekran küçük / ölçekleme yüksekse sütunlar ezilmez; tablo yatay kaydırılabilir olur.
    esnek: {sütun: en_küçük_genişlik}
    """

    def __init__(self, tablo, esnek):
        super().__init__(tablo)
        self.tablo, self.esnek = tablo, esnek
        bas = tablo.horizontalHeader()
        for s in esnek:
            bas.setSectionResizeMode(s, QHeaderView.Fixed)
        tablo.viewport().installEventFilter(self)
        self.ayarla()

    def eventFilter(self, nesne, olay):
        if olay.type() == QEvent.Resize:
            self.ayarla()
        return False

    def ayarla(self):
        t = self.tablo
        sabit = sum(t.columnWidth(s) for s in range(t.columnCount())
                    if s not in self.esnek and not t.isColumnHidden(s))
        kalan = t.viewport().width() - sabit
        toplam_min = sum(self.esnek.values()) or 1
        for s, en_az in self.esnek.items():
            t.setColumnWidth(s, max(en_az, int(kalan * en_az / toplam_min)))
