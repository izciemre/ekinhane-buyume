"""Alınmış yedeklerin listesi."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from .. import yedekleme, yollar
from . import ortak

SUTUNLAR = ["Tarih", "Firma / Lokasyon", "IP Adresi", "Model", "Zip boyutu"]


class GecmisSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        self.kayitlar = []
        sayfa, d = ortak.sayfa_iskeleti("Yedek Geçmişi",
                                        "Bu bilgisayarda alınmış tüm yedekler. Çift tıklayınca "
                                        "Excel raporu açılır.")
        dis = QVBoxLayout(self)
        dis.setContentsMargins(0, 0, 0, 0)
        dis.addWidget(sayfa)
        arac = QHBoxLayout()
        self.arama = QLineEdit()
        self.arama.setPlaceholderText("Ara: firma, IP, model...")
        self.arama.setClearButtonEnabled(True)
        self.arama.setMaximumWidth(280)
        self.arama.textChanged.connect(self._filtrele)
        self.ozet = QLabel("")
        self.ozet.setObjectName("soluk")
        yenile = ortak.buton("Yenile", "yenile")
        kok_btn = ortak.buton("Yedek Klasörü", "klasor")
        arac.addWidget(self.arama)
        arac.addSpacing(10)
        arac.addWidget(self.ozet)
        arac.addStretch(1)
        arac.addWidget(yenile)
        arac.addWidget(kok_btn)
        d.addLayout(arac)
        self.tablo = QTableWidget(0, len(SUTUNLAR))
        self.tablo.setHorizontalHeaderLabels(SUTUNLAR)
        self.tablo.verticalHeader().hide()
        self.tablo.setAlternatingRowColors(True)
        self.tablo.setShowGrid(False)
        self.tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tablo.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tablo.verticalHeader().setDefaultSectionSize(34)
        bas = self.tablo.horizontalHeader()
        bas.setHighlightSections(False)
        bas.setSectionResizeMode(QHeaderView.Stretch)
        bas.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        bas.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.tablo.cellDoubleClicked.connect(lambda s, _c: self._ac("rapor"))
        self.tablo.itemSelectionChanged.connect(self._secim)
        d.addWidget(self.tablo, 1)
        self.bos = QLabel("Henüz yedek alınmamış.")
        self.bos.setObjectName("bos")
        self.bos.setAlignment(Qt.AlignCenter)
        d.addWidget(self.bos)
        alt = QHBoxLayout()
        alt.addStretch(1)
        self.excel_btn = ortak.buton("Excel Raporunu Aç", "excel")
        self.klasor_btn = ortak.buton("Klasörü Aç", "klasor")
        for b in (self.excel_btn, self.klasor_btn):
            alt.addWidget(b)
        d.addLayout(alt)
        self.excel_btn.clicked.connect(lambda: self._ac("rapor"))
        self.klasor_btn.clicked.connect(lambda: self._ac("klasor"))
        yenile.clicked.connect(self.yenile)
        kok_btn.clicked.connect(lambda: ortak.dosya_ac(yollar.yedek_kok()) or
                                ortak.bilgi(self, "Yedek klasörü", "Henüz yedek klasörü oluşmadı."))
        self._secim()

    def yenile(self):
        self.kayitlar = yedekleme.yedek_gecmisi()
        self.tablo.setRowCount(len(self.kayitlar))
        for i, k in enumerate(self.kayitlar):
            for s, deger in enumerate([k["tarih"].strftime("%d.%m.%Y  %H:%M"), k["firma"] or "—",
                                       k["ip"], k["model"] or "—", ortak.boyut_metni(k["boyut"])]):
                h = QTableWidgetItem(deger)
                if s == 4:
                    h.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.tablo.setItem(i, s, h)
        cihaz_sayisi = len({k["ip"] for k in self.kayitlar})
        self.ozet.setText("%d yedek  •  %d farklı cihaz" % (len(self.kayitlar), cihaz_sayisi)
                          if self.kayitlar else "")
        self.bos.setVisible(not self.kayitlar)
        self.tablo.setVisible(bool(self.kayitlar))
        self._filtrele()

    def _filtrele(self):
        aranan = self.arama.text().strip().lower()
        for i, k in enumerate(self.kayitlar):
            metin = " ".join([k["firma"], k["ip"], k["model"]]).lower()
            self.tablo.setRowHidden(i, bool(aranan) and aranan not in metin)

    def _secim(self):
        var = bool(self.tablo.selectionModel().selectedRows())
        self.excel_btn.setEnabled(var)
        self.klasor_btn.setEnabled(var)

    def _ac(self, alan):
        satirlar = self.tablo.selectionModel().selectedRows()
        if satirlar:
            ortak.dosya_ac(self.kayitlar[satirlar[0].row()][alan])
