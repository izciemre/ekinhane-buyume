"""Çok lokasyonlu özet: her firma/lokasyonun son yedek durumu."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QSizePolicy,
                               QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from .. import yedekleme
from . import ortak, tema

SUTUNLAR = ["", "Firma / Lokasyon", "Cihaz", "Yedek sayısı", "Son yedek", "Durum"]
ESKI_GUN = 35  # bu kadar gündür yedek alınmadıysa uyarı


class LokasyonlarSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        self.ozetler = []
        sayfa, d = ortak.sayfa_iskeleti(
            "Lokasyonlar",
            "Yedek aldığınız tüm firma/lokasyonların son durumu. Uzun süredir yedek alınmayan "
            "lokasyonlar kırmızı/sarı işaretlenir.")
        dis = QVBoxLayout(self)
        dis.setContentsMargins(0, 0, 0, 0)
        dis.addWidget(sayfa)

        # özet kutuları
        self.kutu_satiri = QHBoxLayout()
        d.addLayout(self.kutu_satiri)

        arac = QHBoxLayout()
        self.ozet = QLabel("")
        self.ozet.setObjectName("soluk")
        yenile = ortak.buton("Yenile", "yenile")
        arac.addWidget(self.ozet)
        arac.addStretch(1)
        arac.addWidget(yenile)
        d.addLayout(arac)

        self.tablo = QTableWidget(0, len(SUTUNLAR))
        self.tablo.setHorizontalHeaderLabels(SUTUNLAR)
        self.tablo.verticalHeader().hide()
        self.tablo.setAlternatingRowColors(True)
        self.tablo.setShowGrid(False)
        self.tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tablo.verticalHeader().setDefaultSectionSize(38)
        bas = self.tablo.horizontalHeader()
        bas.setHighlightSections(False)
        bas.setSectionResizeMode(1, QHeaderView.Stretch)
        bas.setSectionResizeMode(5, QHeaderView.Stretch)
        for s, g in [(0, 34), (2, 80), (3, 100), (4, 150)]:
            bas.setSectionResizeMode(s, QHeaderView.Fixed)
            self.tablo.setColumnWidth(s, g)
        d.addWidget(self.tablo, 1)
        self.bos = QLabel("Henüz yedek alınmamış.\n\nCihazlar sayfasından bir firma adı girip yedek "
                          "aldığınızda burada görünür.")
        self.bos.setObjectName("bos")
        self.bos.setAlignment(Qt.AlignCenter)
        self.bos.setWordWrap(True)
        d.addWidget(self.bos, 1)
        yenile.clicked.connect(self.yenile)

    def _kutu(self, sayi, etiket, renk):
        w = QWidget()
        w.setObjectName("ozetKutu")
        w.setStyleSheet("QWidget#ozetKutu{background:white;border:1px solid %s;border-radius:8px;}"
                        % tema.KENARLIK)
        w.setMinimumWidth(170)
        w.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        v = QVBoxLayout(w)
        v.setContentsMargins(18, 14, 18, 14)
        v.setSpacing(2)
        e = QLabel(etiket)
        e.setObjectName("soluk")
        s = QLabel(str(sayi))
        s.setStyleSheet("font-size:22pt;font-weight:700;color:%s;" % renk)
        v.addWidget(e)
        v.addWidget(s)
        return w

    def yenile(self):
        self.ozetler = yedekleme.lokasyon_ozeti()
        # üst kutular
        while self.kutu_satiri.count():
            w = self.kutu_satiri.takeAt(0).widget()
            if w:
                w.deleteLater()
        toplam_cihaz = sum(o["cihaz_sayisi"] for o in self.ozetler)
        gecikmis = sum(1 for o in self.ozetler if (o["gun_once"] or 0) >= ESKI_GUN)
        self.kutu_satiri.addWidget(self._kutu(len(self.ozetler), "Lokasyon", tema.LACIVERT))
        self.kutu_satiri.addWidget(self._kutu(toplam_cihaz, "Cihaz", tema.MAVI))
        self.kutu_satiri.addWidget(self._kutu(gecikmis, "Yedeği geciken lokasyon",
                                              tema.KIRMIZI if gecikmis else tema.YESIL))
        self.kutu_satiri.addStretch(1)

        self.tablo.setRowCount(len(self.ozetler))
        for i, o in enumerate(self.ozetler):
            gun = o["gun_once"]
            if gun is None:
                onem, durum = "uyari", "Son yedek bilinmiyor"
            elif gun >= ESKI_GUN:
                onem, durum = "hata", "%d gündür yedek alınmadı" % gun
            elif gun >= 7:
                onem, durum = "uyari", "%d gün önce" % gun
            else:
                onem, durum = "bilgi", ("bugün" if gun == 0 else "%d gün önce" % gun)
            renk = {"hata": tema.KIRMIZI, "uyari": tema.SARI, "bilgi": tema.YESIL}[onem]
            ikon = {"hata": "hata", "uyari": "bekle", "bilgi": "tamam"}[onem]
            im = QTableWidgetItem()
            im.setIcon(tema.simge(ikon, renk, 15))
            self.tablo.setItem(i, 0, im)
            self.tablo.setItem(i, 1, QTableWidgetItem(o["firma"]))
            self.tablo.setItem(i, 2, QTableWidgetItem(str(o["cihaz_sayisi"])))
            self.tablo.setItem(i, 3, QTableWidgetItem(str(o["yedek_sayisi"])))
            self.tablo.setItem(i, 4, QTableWidgetItem(
                o["son_yedek"].strftime("%d.%m.%Y %H:%M") if o["son_yedek"] else "—"))
            dh = QTableWidgetItem(durum)
            dh.setForeground(QColor(renk))
            if onem != "bilgi":
                f = dh.font(); f.setBold(True); dh.setFont(f)
            self.tablo.setItem(i, 5, dh)
        self.ozet.setText("%d lokasyon  •  %d cihaz" % (len(self.ozetler), toplam_cihaz)
                          if self.ozetler else "")
        self.bos.setVisible(not self.ozetler)
        self.tablo.setVisible(bool(self.ozetler))
