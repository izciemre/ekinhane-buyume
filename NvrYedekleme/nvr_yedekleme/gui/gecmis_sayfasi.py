"""Alınmış yedeklerin listesi, PDF açma ve iki yedeği karşılaştırma."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QDialogButtonBox, QDialog, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from .. import analiz, yedekleme, yollar
from . import ortak, tema

SUTUNLAR = ["Tarih", "Firma / Lokasyon", "IP Adresi", "Model", "Zip boyutu"]


class KarsilastirDialog(QDialog):
    """İki yedeğin ayrıştırılmış verisini karşılaştırıp farkları listeler."""

    def __init__(self, eski_kayit, yeni_kayit, ebeveyn=None):
        super().__init__(ebeveyn)
        self.setWindowTitle("Yedek karşılaştırma")
        self.setMinimumSize(640, 480)
        d = QVBoxLayout(self)
        d.setContentsMargins(18, 16, 18, 14)
        baslik = QLabel("%s  —  %s\n%s  →  %s" % (
            yeni_kayit["ip"], yeni_kayit["model"] or "",
            eski_kayit["tarih"].strftime("%d.%m.%Y %H:%M"),
            yeni_kayit["tarih"].strftime("%d.%m.%Y %H:%M")))
        baslik.setObjectName("kartBaslik")
        d.addWidget(baslik)
        alt = QLabel("Eski yedekten yeni yedeğe neyin değiştiği:")
        alt.setObjectName("soluk")
        d.addWidget(alt)

        eski = yedekleme.veri_oku(eski_kayit)
        yeni = yedekleme.veri_oku(yeni_kayit)
        self.liste = QTableWidget(0, 2)
        self.liste.setHorizontalHeaderLabels(["", "Değişiklik"])
        self.liste.verticalHeader().hide()
        self.liste.setShowGrid(False)
        self.liste.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.liste.setWordWrap(True)
        bas = self.liste.horizontalHeader()
        bas.setHighlightSections(False)
        bas.setSectionResizeMode(0, QHeaderView.Fixed)
        self.liste.setColumnWidth(0, 44)
        bas.setSectionResizeMode(1, QHeaderView.Stretch)
        d.addWidget(self.liste, 1)

        if eski is None or yeni is None:
            self.liste.hide()
            uyari = QLabel("Bu yedeklerden en az birinde karşılaştırma verisi (veri.json) yok.\n"
                           "Karşılaştırma, bu yeni sürümle alınmış yedekler arasında çalışır.")
            uyari.setWordWrap(True)
            uyari.setObjectName("soluk")
            d.addWidget(uyari)
        else:
            self._doldur(analiz.karsilastir(eski, yeni))

        dugmeler = QDialogButtonBox(QDialogButtonBox.Close)
        dugmeler.button(QDialogButtonBox.Close).setText("Kapat")
        dugmeler.rejected.connect(self.reject)
        dugmeler.accepted.connect(self.accept)
        d.addWidget(dugmeler)

    def _doldur(self, farklar):
        renk = {"ekle": tema.YESIL, "cikar": tema.KIRMIZI, "degis": tema.SARI,
                "bilgi": tema.METIN_SOLUK}
        ikon = {"ekle": "ekle", "cikar": "sil", "degis": "yenile", "bilgi": "tamam"}
        self.liste.setRowCount(len(farklar))
        self.liste.verticalHeader().setDefaultSectionSize(30)
        for i, (tur, metin) in enumerate(farklar):
            im = QTableWidgetItem()
            im.setIcon(tema.simge(ikon[tur], renk[tur], 15))
            self.liste.setItem(i, 0, im)
            h = QTableWidgetItem(metin)
            h.setForeground(QColor(renk[tur]))
            self.liste.setItem(i, 1, h)
        self.liste.resizeRowsToContents()


class GecmisSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        self.kayitlar = []
        sayfa, d = ortak.sayfa_iskeleti(
            "Yedek Geçmişi",
            "Bu bilgisayarda alınmış tüm yedekler. Çift tıklayınca Excel raporu açılır. Aynı "
            "cihazın iki yedeğini seçip 'Karşılaştır' ile neyin değiştiğini görebilirsiniz.")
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
        self.tablo.setSelectionMode(QAbstractItemView.ExtendedSelection)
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
        self.ipucu = QLabel("İpucu: aynı cihazın iki yedeğini seçin → Karşılaştır")
        self.ipucu.setObjectName("soluk")
        alt.addWidget(self.ipucu)
        alt.addStretch(1)
        self.karsilastir_btn = ortak.buton("Karşılaştır", "yenile")
        self.excel_btn = ortak.buton("Excel Raporunu Aç", "excel")
        self.pdf_btn = ortak.buton("PDF Raporunu Aç", "islem")
        self.klasor_btn = ortak.buton("Klasörü Aç", "klasor")
        for b in (self.karsilastir_btn, self.excel_btn, self.pdf_btn, self.klasor_btn):
            alt.addWidget(b)
        d.addLayout(alt)
        self.karsilastir_btn.clicked.connect(self._karsilastir)
        self.excel_btn.clicked.connect(lambda: self._ac("rapor"))
        self.pdf_btn.clicked.connect(lambda: self._ac("pdf"))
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

    def _secili_kayitlar(self):
        return [self.kayitlar[r.row()] for r in self.tablo.selectionModel().selectedRows()]

    def _secim(self):
        secili = self._secili_kayitlar()
        self.excel_btn.setEnabled(len(secili) == 1)
        self.pdf_btn.setEnabled(len(secili) == 1 and bool(secili and secili[0].get("pdf")))
        self.klasor_btn.setEnabled(len(secili) == 1)
        # Karşılaştır: tam 2 kayıt ve aynı IP
        uygun = len(secili) == 2 and secili[0]["ip"] == secili[1]["ip"]
        self.karsilastir_btn.setEnabled(uygun)
        if len(secili) == 2 and not uygun:
            self.ipucu.setText("Karşılaştırma için aynı cihazın (aynı IP) iki yedeğini seçin")
        else:
            self.ipucu.setText("İpucu: aynı cihazın iki yedeğini seçin → Karşılaştır")

    def _karsilastir(self):
        secili = self._secili_kayitlar()
        if len(secili) != 2:
            return
        ikisi = sorted(secili, key=lambda k: k["tarih"])  # eski, yeni
        KarsilastirDialog(ikisi[0], ikisi[1], self).exec()

    def _ac(self, alan):
        secili = self._secili_kayitlar()
        if len(secili) == 1:
            if not ortak.dosya_ac(secili[0].get(alan, "")):
                ortak.bilgi(self, "Dosya yok", "Bu yedekte böyle bir dosya bulunamadı.")
