"""Cihazlar: ağ taraması, elle IP ekleme, giriş bilgileri, yedeklemeyi başlatma."""

import ipaddress

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                               QFormLayout, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QProgressBar, QSpinBox, QStackedLayout, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from .. import kesif
from . import isciler, ortak, tema

SUTUNLAR = ["", "Marka", "IP Adresi", "Port", "Model", "Cihaz Adı", "Seri No", "Tür",
            "Kullanıcı", "Şifre"]
S_SEC, S_MARKA, S_IP, S_PORT, S_MODEL, S_AD, S_SN, S_TUR, S_KADI, S_SIFRE = range(10)


class IpEkleDialog(QDialog):
    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self.setWindowTitle("IP adresi ile cihaz ekle")
        self.setMinimumWidth(420)
        d = QVBoxLayout(self)
        d.setContentsMargins(20, 18, 20, 16)
        aciklama = QLabel("Tarama ile bulunamayan (farklı ağdaki / VPN arkasındaki) kayıt cihazını "
                          "elle ekleyin. Marka otomatik tespit edilir.")
        aciklama.setWordWrap(True)
        aciklama.setObjectName("soluk")
        d.addWidget(aciklama)
        form = QFormLayout()
        form.setSpacing(10)
        self.ip = QLineEdit()
        self.ip.setPlaceholderText("örn. 192.168.1.108")
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(80)
        self.marka = QComboBox()
        self.marka.addItems(["Otomatik tespit", "Dahua", "Hikvision"])
        form.addRow("IP adresi", self.ip)
        form.addRow("HTTP portu", self.port)
        form.addRow("Marka", self.marka)
        d.addLayout(form)
        self.durum = QLabel("")
        self.durum.setObjectName("soluk")
        d.addWidget(self.durum)
        self.dugmeler = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.dugmeler.button(QDialogButtonBox.Ok).setText("Ekle")
        self.dugmeler.button(QDialogButtonBox.Ok).setObjectName("birincil")
        self.dugmeler.button(QDialogButtonBox.Cancel).setText("Vazgeç")
        self.dugmeler.accepted.connect(self._kontrol)
        self.dugmeler.rejected.connect(self.reject)
        d.addWidget(self.dugmeler)
        self.sonuc_marka = ""

    def _kontrol(self):
        ip = self.ip.text().strip()
        try:
            ipaddress.ip_address(ip)
        except ValueError:
            if not ip or " " in ip:
                self.durum.setText("Geçerli bir IP adresi veya alan adı girin.")
                return
        if self.marka.currentIndex() > 0:
            self.sonuc_marka = self.marka.currentText()
            self.accept()
            return
        self.durum.setText("Marka tespit ediliyor...")
        self.dugmeler.setEnabled(False)
        isci = isciler.MarkaIscisi(ip, self.port.value())
        isci.bitti.connect(self._tespit_bitti)
        isci.hata.connect(lambda h: self._tespit_bitti(""))
        isciler.baslat(self, isci)

    def _tespit_bitti(self, marka):
        self.dugmeler.setEnabled(True)
        if marka:
            self.sonuc_marka = marka
            self.accept()
        else:
            self.durum.setText("Marka otomatik tespit edilemedi (cihaz erişilemiyor olabilir). "
                               "Listeden markayı seçip tekrar 'Ekle'ye basın.")

    def cihaz(self):
        return kesif.Cihaz(self.sonuc_marka, self.ip.text().strip(), http_port=self.port.value())


class CihazlarSayfasi(QWidget):
    yedekleme_istendi = Signal(str, list, bool)  # firma, [(Cihaz, kadi, sifre)], mail

    def __init__(self):
        super().__init__()
        self.cihazlar = []  # Cihaz listesi (tablo satırlarıyla aynı sıra)
        sayfa, d = ortak.sayfa_iskeleti(
            "Cihazlar", "Ağdaki Dahua ve Hikvision kayıt cihazlarını bulun, seçin ve tek tıkla "
                        "tüm yapılandırmalarının yedeğini alın.")
        dis = QVBoxLayout(self)
        dis.setContentsMargins(0, 0, 0, 0)
        dis.addWidget(sayfa)

        # --- giriş bilgileri kartı
        giris_kart, gd = ortak.kart("Yedekleme bilgileri")
        izgara = QGridLayout()
        izgara.setHorizontalSpacing(14)
        izgara.setVerticalSpacing(4)
        self.firma = QLineEdit()
        self.firma.setPlaceholderText("örn. Merkez Mağaza (isteğe bağlı)")
        self.kadi = QLineEdit("admin")
        self.sifre = ortak.sifre_kutusu("Kayıt cihazı şifresi")
        for sutun, (etiket, alan) in enumerate([("Firma / Lokasyon", self.firma),
                                                ("Kullanıcı adı", self.kadi),
                                                ("Şifre", self.sifre)]):
            e = QLabel(etiket)
            e.setObjectName("soluk")
            izgara.addWidget(e, 0, sutun)
            izgara.addWidget(alan, 1, sutun)
        izgara.setColumnStretch(0, 3)
        izgara.setColumnStretch(1, 2)
        izgara.setColumnStretch(2, 2)
        gd.addLayout(izgara)
        ipucu = QLabel("Cihazların şifreleri farklıysa tablodaki <b>Kullanıcı</b> / <b>Şifre</b> "
                       "hücresine çift tıklayıp o cihaza özel girebilirsiniz. Boş hücrede yukarıdaki "
                       "bilgiler kullanılır.")
        ipucu.setObjectName("soluk")
        ipucu.setWordWrap(True)
        gd.addWidget(ipucu)
        d.addWidget(giris_kart)

        # --- araç çubuğu
        arac = QHBoxLayout()
        self.tara_btn = ortak.buton("Ağı Tara", "tarama", "birincil")
        self.tara_btn.setMinimumWidth(130)
        self.ekle_btn = ortak.buton("IP ile Ekle", "ekle")
        self.tumu = QCheckBox("Kameraları ve diğer cihazları da göster")
        self.tumu.toggled.connect(self._filtrele)
        self.arama = QLineEdit()
        self.arama.setPlaceholderText("Ara: IP, model, ad...")
        self.arama.setClearButtonEnabled(True)
        self.arama.setMaximumWidth(230)
        self.arama.textChanged.connect(self._filtrele)
        arac.addWidget(self.tara_btn)
        arac.addWidget(self.ekle_btn)
        arac.addSpacing(10)
        arac.addWidget(self.tumu)
        arac.addStretch(1)
        arac.addWidget(self.arama)
        d.addLayout(arac)

        self.tarama_cubugu = QProgressBar()
        self.tarama_cubugu.setRange(0, 0)
        self.tarama_cubugu.setFixedHeight(4)
        self.tarama_cubugu.hide()
        d.addWidget(self.tarama_cubugu)

        # --- tablo + boş durum
        yigin_kap = QWidget()
        self.yigin = QStackedLayout(yigin_kap)
        self.bos = QLabel()
        self.bos.setObjectName("bos")
        self.bos.setAlignment(Qt.AlignCenter)
        self.bos.setWordWrap(True)
        self._bos_metni("Henüz cihaz yok.\n\n'Ağı Tara' ile bu bilgisayarın bağlı olduğu ağdaki "
                        "kayıt cihazlarını bulun\nveya 'IP ile Ekle' ile cihazı elle ekleyin.")
        bos_kap = ortak.kart()[0]
        bos_d = bos_kap.layout()
        bos_d.addWidget(self.bos)
        self.tablo = QTableWidget(0, len(SUTUNLAR))
        self.tablo.setHorizontalHeaderLabels(SUTUNLAR)
        self.tablo.verticalHeader().hide()
        self.tablo.setAlternatingRowColors(True)
        self.tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tablo.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        self.tablo.setShowGrid(False)
        self.tablo.setWordWrap(False)
        self.tablo.setItemDelegateForColumn(S_SIFRE, ortak.SifreDelegesi(self.tablo))
        self.tablo.setItemDelegateForColumn(S_KADI, ortak.YerTutucuDelegesi(self.tablo))
        bas = self.tablo.horizontalHeader()
        bas.setHighlightSections(False)
        for s, gen in [(S_SEC, 34), (S_MARKA, 96), (S_IP, 120), (S_PORT, 56), (S_TUR, 108),
                       (S_KADI, 96), (S_SIFRE, 96)]:
            bas.setSectionResizeMode(s, QHeaderView.Fixed)
            self.tablo.setColumnWidth(s, gen)
        for s in (S_MODEL, S_AD, S_SN):
            bas.setSectionResizeMode(s, QHeaderView.Stretch)
        self.tablo.verticalHeader().setDefaultSectionSize(36)
        self.tablo.itemChanged.connect(self._secim_degisti)
        self.yigin.addWidget(bos_kap)
        self.yigin.addWidget(self.tablo)
        d.addWidget(yigin_kap, 1)

        # --- alt çubuk
        alt = QHBoxLayout()
        self.tumunu_sec = QCheckBox("Tümünü seç")
        self.tumunu_sec.toggled.connect(self._tumunu_sec)
        self.secim_etiket = QLabel("")
        self.secim_etiket.setObjectName("soluk")
        self.mail = QCheckBox("Bitince sonucu mail ile gönder")
        self.mail.setChecked(True)
        self.yedekle_btn = ortak.buton("Seçilenleri Yedekle", "yedek", "birincil")
        self.yedekle_btn.setMinimumWidth(190)
        self.yedekle_btn.setIconSize(QSize(16, 16))
        self.yedekle_btn.setEnabled(False)
        alt.addWidget(self.tumunu_sec)
        alt.addSpacing(8)
        alt.addWidget(self.secim_etiket)
        alt.addStretch(1)
        alt.addWidget(self.mail)
        alt.addSpacing(10)
        alt.addWidget(self.yedekle_btn)
        d.addLayout(alt)

        self.tara_btn.clicked.connect(self.tara)
        self.ekle_btn.clicked.connect(self.ip_ekle)
        self.yedekle_btn.clicked.connect(self._yedekle)
        self._secim_degisti()

    # ------------------------------------------------------------------ tablo
    def _bos_metni(self, metin):
        self.bos.setText(metin)

    def _hucre(self, metin, duzenlenebilir=False, hizala=None):
        h = QTableWidgetItem("" if metin is None else str(metin))
        bayrak = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        if duzenlenebilir:
            bayrak |= Qt.ItemIsEditable
        h.setFlags(bayrak)
        if hizala:
            h.setTextAlignment(hizala)
        return h

    def cihaz_ekle(self, cihaz, secili=None):
        for i, c in enumerate(self.cihazlar):  # aynı IP varsa güncelle
            if c.ip == cihaz.ip:
                self.cihazlar[i] = cihaz
                self._satir_yaz(i, cihaz, secili)
                return
        self.cihazlar.append(cihaz)
        self.tablo.insertRow(self.tablo.rowCount())
        self._satir_yaz(self.tablo.rowCount() - 1, cihaz, secili)

    def _satir_yaz(self, satir, cihaz, secili=None):
        self.tablo.blockSignals(True)
        kayit = cihaz.kayit_cihazi or not cihaz.model  # elle eklenen = kayıt cihazı varsayılır
        sec = QTableWidgetItem()
        sec.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable | Qt.ItemIsSelectable)
        sec.setCheckState(Qt.Checked if (kayit if secili is None else secili) else Qt.Unchecked)
        self.tablo.setItem(satir, S_SEC, sec)
        marka = self._hucre(cihaz.marka)
        marka.setForeground(QColor(tema.DAHUA_RENK if cihaz.marka == "Dahua" else tema.HIK_RENK))
        f = marka.font(); f.setBold(True); marka.setFont(f)
        self.tablo.setItem(satir, S_MARKA, marka)
        self.tablo.setItem(satir, S_IP, self._hucre(cihaz.ip))
        self.tablo.setItem(satir, S_PORT, self._hucre(cihaz.http_port, True))
        self.tablo.setItem(satir, S_MODEL, self._hucre(cihaz.model or cihaz.sinif or "—"))
        self.tablo.setItem(satir, S_AD, self._hucre(cihaz.ad))
        self.tablo.setItem(satir, S_SN, self._hucre(cihaz.sn))
        tur = self._hucre("Kayıt cihazı" if kayit else "Kamera / diğer")
        tur.setForeground(QColor(tema.YESIL if kayit else tema.METIN_SOLUK))
        self.tablo.setItem(satir, S_TUR, tur)
        if not self.tablo.item(satir, S_KADI):
            self.tablo.setItem(satir, S_KADI, self._hucre("", True))
            self.tablo.setItem(satir, S_SIFRE, self._hucre("", True))
        self.tablo.blockSignals(False)
        self._filtrele()
        self._secim_degisti()

    def _filtrele(self):
        aranan = self.arama.text().strip().lower()
        gorunen = 0
        for satir, c in enumerate(self.cihazlar):
            kayit = c.kayit_cihazi or not c.model
            metin = " ".join([c.ip, c.model, c.ad, c.sn, c.marka]).lower()
            gizle = (not self.tumu.isChecked() and not kayit) or (aranan and aranan not in metin)
            self.tablo.setRowHidden(satir, bool(gizle))
            gorunen += 0 if gizle else 1
        diger = sum(1 for c in self.cihazlar if not (c.kayit_cihazi or not c.model))
        self.tumu.setText("Kameraları ve diğer cihazları da göster" + (" (%d)" % diger if diger else ""))
        self.yigin.setCurrentIndex(1 if gorunen else 0)
        if self.cihazlar and not gorunen:
            self._bos_metni("Filtreye uyan cihaz yok.\n\n%d cihaz bulundu; kameraları görmek için "
                            "'Kameraları ve diğer cihazları da göster' kutusunu işaretleyin."
                            % len(self.cihazlar))

    def _secim_degisti(self, *_):
        n = len(self.secili_satirlar())
        self.secim_etiket.setText("%d cihaz seçili" % n if self.cihazlar else "")
        self.yedekle_btn.setEnabled(n > 0)
        self.yedekle_btn.setText("Seçilenleri Yedekle" + (" (%d)" % n if n else ""))

    def secili_satirlar(self):
        return [s for s in range(self.tablo.rowCount())
                if not self.tablo.isRowHidden(s) and self.tablo.item(s, S_SEC)
                and self.tablo.item(s, S_SEC).checkState() == Qt.Checked]

    def _tumunu_sec(self, durum):
        self.tablo.blockSignals(True)
        for s in range(self.tablo.rowCount()):
            if not self.tablo.isRowHidden(s):
                self.tablo.item(s, S_SEC).setCheckState(Qt.Checked if durum else Qt.Unchecked)
        self.tablo.blockSignals(False)
        self._secim_degisti()

    # ------------------------------------------------------------------ eylemler
    def tara(self):
        self.tara_btn.setEnabled(False)
        self.tara_btn.setText("Taranıyor...")
        self.tarama_cubugu.show()
        isci = isciler.TaramaIscisi()
        isci.bitti.connect(self._tarama_bitti)
        isci.hata.connect(lambda h: (self._tarama_bitti([]), ortak.uyari(self, "Tarama hatası", h)))
        isciler.baslat(self, isci)

    def _tarama_bitti(self, bulunanlar):
        self.tara_btn.setEnabled(True)
        self.tara_btn.setText("Yeniden Tara" if bulunanlar or self.cihazlar else "Ağı Tara")
        self.tarama_cubugu.hide()
        for c in bulunanlar:
            self.cihaz_ekle(c)
        if not bulunanlar and not self.cihazlar:
            self._bos_metni("Ağda cihaz bulunamadı.\n\nGüvenlik duvarı (Windows Defender) UDP "
                            "37810 / 37020 yanıtlarını engelliyor olabilir\nveya cihazlar farklı bir "
                            "ağda olabilir — 'IP ile Ekle' ile elle ekleyebilirsiniz.")
            self.yigin.setCurrentIndex(0)
        if hasattr(self.window(), "durum_yaz"):
            kayit = sum(1 for c in bulunanlar if c.kayit_cihazi)
            self.window().durum_yaz("Tarama bitti: %d kayıt cihazı, %d diğer cihaz bulundu."
                                    % (kayit, len(bulunanlar) - kayit))

    def ip_ekle(self):
        dlg = IpEkleDialog(self)
        if dlg.exec() == QDialog.Accepted:
            self.cihaz_ekle(dlg.cihaz(), secili=True)

    def _yedekle(self):
        varsayilan_kadi = self.kadi.text().strip() or "admin"
        varsayilan_sifre = self.sifre.text()
        secimler, sifresiz = [], []
        for s in self.secili_satirlar():
            c = self.cihazlar[s]
            try:
                c.http_port = int(self.tablo.item(s, S_PORT).text() or 80)
            except ValueError:
                c.http_port = 80
            kadi = self.tablo.item(s, S_KADI).text().strip() or varsayilan_kadi
            sifre = self.tablo.item(s, S_SIFRE).text() or varsayilan_sifre
            if not sifre:
                sifresiz.append(c.ip)
            secimler.append((c, kadi, sifre))
        if sifresiz:
            ortak.uyari(self, "Şifre gerekli",
                        "Şu cihazlar için şifre girilmedi:\n  %s\n\nYukarıdaki 'Şifre' alanına "
                        "ortak şifreyi yazın veya tablodaki Şifre hücresine çift tıklayın."
                        % "\n  ".join(sifresiz))
            self.sifre.setFocus()
            return
        self.yedekleme_istendi.emit(self.firma.text().strip(), secimler, self.mail.isChecked())

    def mesgul(self, durum):
        for w in (self.tara_btn, self.ekle_btn, self.yedekle_btn):
            w.setEnabled(not durum)
        if not durum:
            self._secim_degisti()

    def otomatik_tarama(self):
        QTimer.singleShot(400, self.tara)
