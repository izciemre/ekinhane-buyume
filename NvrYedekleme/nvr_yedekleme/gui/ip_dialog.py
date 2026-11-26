"""IP değiştirme penceresi: tek cihaz ya da birden çok cihaza sıralı IP verme."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QDialog, QGridLayout, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QTableWidget, QTableWidgetItem,
                               QVBoxLayout)

from .. import ip_degistir as ipd
from . import isciler, ortak, tema

D_SEC, D_MARKA, D_CIHAZ, D_ESKI, D_YENI, D_DURUM = range(6)


class _IpIscisi(isciler._Isci):
    adim = Signal(int, str, str)       # satır, metin, renk
    degisti = Signal(int, str)         # satır, yeni ip (başarılı)

    def __init__(self, isler, maske, gecit, ping_kontrol):
        super().__init__()
        self.isler, self.maske, self.gecit, self.ping_kontrol = isler, maske, gecit, ping_kontrol

    def calis(self):
        basarili = 0
        for satir, cihaz, kadi, sifre, yeni in self.isler:
            if self.iptal.is_set():
                break
            if self.ping_kontrol:
                self.adim.emit(satir, "IP boş mu kontrol ediliyor...", tema.VURGU)
                if ipd.ip_kullanimda_mi(yeni):
                    self.adim.emit(satir, "Atlandı: %s başka bir cihazda kullanımda" % yeni,
                                   tema.SARI)
                    continue
            self.adim.emit(satir, "Değiştiriliyor...", tema.VURGU)
            try:
                durum, aciklama = ipd.ip_degistir(cihaz, kadi, sifre, yeni, self.maske, self.gecit)
            except ipd.IpHatasi as h:
                self.adim.emit(satir, str(h), tema.KIRMIZI)
                continue
            except Exception as h:  # noqa: BLE001
                self.adim.emit(satir, "Hata: %s" % h, tema.KIRMIZI)
                continue
            basarili += 1
            self.degisti.emit(satir, yeni)
            self.adim.emit(satir, aciklama, tema.YESIL if durum == "tamam" else tema.SARI)
        return basarili


class IpDegistirDialog(QDialog):
    """isler: [(sayfa_satiri, cihaz, kadi, sifre)], dolu: diğer cihazların / PC'nin IP'leri."""

    def __init__(self, isler, dolu, ebeveyn=None):
        super().__init__(ebeveyn)
        self.isler = isler
        self.dolu = set(dolu)
        self.degisenler = {}  # sayfa satırı → yeni IP
        self._calisiyor = False
        tekil = len(isler) == 1
        self.setWindowTitle("IP adresi değiştir" if tekil else "Sıralı IP ver (%d cihaz)" % len(isler))
        self.setMinimumSize(820, 300 if tekil else 460)

        d = QVBoxLayout(self)
        d.setContentsMargins(20, 18, 20, 16)
        d.setSpacing(12)

        ilk = isler[0][1]
        izgara = QGridLayout()
        izgara.setHorizontalSpacing(12)
        izgara.setVerticalSpacing(4)
        self.baslangic = QLineEdit(ilk.ip)
        self.maske = QLineEdit(ilk.maske or "255.255.255.0")
        self.gecit = QLineEdit(ilk.gecit or ".".join(ilk.ip.split(".")[:3] + ["1"]))
        alanlar = [("Yeni IP" if tekil else "Başlangıç IP", self.baslangic),
                   ("Alt ağ maskesi", self.maske), ("Ağ geçidi", self.gecit)]
        for sutun, (etiket, alan) in enumerate(alanlar):
            e = QLabel(etiket)
            e.setObjectName("soluk")
            izgara.addWidget(e, 0, sutun)
            izgara.addWidget(alan, 1, sutun)
        self.doldur_btn = ortak.buton("Sıralı Doldur", "yenile",
                                      ipucu="Başlangıç IP'sinden itibaren sırayla IP verir;\n"
                                            "listedeki diğer cihazların IP'lerini atlar.")
        self.doldur_btn.clicked.connect(self.sirali_doldur)
        izgara.addWidget(self.doldur_btn, 1, 3)
        d.addLayout(izgara)
        if tekil:
            self.doldur_btn.hide()
            self.baslangic.textChanged.connect(lambda m: self._yeni_yaz(0, m.strip()))

        self.tablo = QTableWidget(len(isler), 6)
        self.tablo.setHorizontalHeaderLabels(["", "Marka", "Cihaz", "Mevcut IP", "Yeni IP", "Durum"])
        self.tablo.verticalHeader().hide()
        self.tablo.setShowGrid(False)
        self.tablo.setSelectionMode(QAbstractItemView.NoSelection)
        self.tablo.verticalHeader().setDefaultSectionSize(34)
        bas = self.tablo.horizontalHeader()
        bas.setHighlightSections(False)
        for s, g in [(D_SEC, 34), (D_MARKA, 90), (D_ESKI, 120), (D_YENI, 130)]:
            bas.setSectionResizeMode(s, QHeaderView.Fixed)
            self.tablo.setColumnWidth(s, g)
        bas.setSectionResizeMode(D_CIHAZ, QHeaderView.Stretch)
        bas.setSectionResizeMode(D_DURUM, QHeaderView.Stretch)
        for i, (_s, c, _k, _p) in enumerate(isler):
            sec = QTableWidgetItem()
            sec.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
            sec.setCheckState(Qt.Checked)
            self.tablo.setItem(i, D_SEC, sec)
            m = self._salt(c.marka)
            m.setForeground(QColor(tema.DAHUA_RENK if c.marka == "Dahua" else tema.HIK_RENK))
            self.tablo.setItem(i, D_MARKA, m)
            self.tablo.setItem(i, D_CIHAZ, self._salt(" · ".join(
                x for x in (c.model or c.sinif, c.ad) if x) or "—"))
            self.tablo.setItem(i, D_ESKI, self._salt(c.ip))
            yeni = QTableWidgetItem(c.ip)
            yeni.setToolTip("Çift tıklayıp elle değiştirebilirsiniz")
            self.tablo.setItem(i, D_YENI, yeni)
            self.tablo.setItem(i, D_DURUM, self._salt(""))
        if tekil:
            self.tablo.setColumnHidden(D_SEC, True)
            self.tablo.setMaximumHeight(34 + 40)
        d.addWidget(self.tablo, 1)

        self.ping_kontrol = QCheckBox("Uygulamadan önce yeni IP'nin boş olduğunu ping ile kontrol et")
        self.ping_kontrol.setChecked(True)
        d.addWidget(self.ping_kontrol)
        not_ = QLabel("Cihaz bu bilgisayarla aynı ağda olmalı. IP'ler, cihazın tablodaki kullanıcı adı ve "
                      "şifresiyle değiştirilir. Çakışan IP'de yanlış cihaz değişmesin diye önce MAC "
                      "adresi doğrulanır.")
        not_.setObjectName("soluk")
        not_.setWordWrap(True)
        d.addWidget(not_)

        alt = QHBoxLayout()
        alt.addStretch(1)
        self.kapat_btn = ortak.buton("Kapat")
        self.kapat_btn.clicked.connect(self.close)
        self.uygula_btn = ortak.buton("Uygula", "tamam", "birincil")
        self.uygula_btn.setMinimumWidth(130)
        self.uygula_btn.clicked.connect(self.uygula)
        alt.addWidget(self.kapat_btn)
        alt.addWidget(self.uygula_btn)
        d.addLayout(alt)

        if not tekil:
            self.sirali_doldur(sessiz=True)

    def _salt(self, metin):
        h = QTableWidgetItem(metin)
        h.setFlags(Qt.ItemIsEnabled)
        return h

    def _yeni_yaz(self, i, ip):
        self.tablo.item(i, D_YENI).setText(ip)

    def _durum(self, i, metin, renk=None):
        h = self.tablo.item(i, D_DURUM)
        h.setText(metin)
        h.setToolTip(metin)
        h.setForeground(QColor(renk or tema.METIN_SOLUK))

    def _secili(self):
        return [i for i in range(self.tablo.rowCount())
                if self.tablo.isColumnHidden(D_SEC)
                or self.tablo.item(i, D_SEC).checkState() == Qt.Checked]

    def sirali_doldur(self, sessiz=False):
        secili = self._secili()
        if not secili:
            return
        if not ipd.ip_gecerli(self.baslangic.text()) or not ipd.maske_gecerli(self.maske.text()):
            if not sessiz:
                ortak.uyari(self, "Geçersiz değer", "Başlangıç IP'sini ve alt ağ maskesini kontrol edin.")
            return
        try:
            ipler = ipd.sirali_ipler(self.baslangic.text(), len(secili), self.dolu,
                                     self.maske.text().strip())
        except ipd.IpHatasi as h:
            if not sessiz:
                ortak.uyari(self, "Yeterli IP yok", str(h))
            return
        for i, ip in zip(secili, ipler):
            self._yeni_yaz(i, ip)
            self._durum(i, "")

    def _dogrula(self, isler):
        maske, gecit = self.maske.text().strip(), self.gecit.text().strip()
        if not ipd.maske_gecerli(maske):
            return "Alt ağ maskesi geçersiz: %s" % maske
        if not ipd.ip_gecerli(gecit):
            return "Ağ geçidi geçersiz: %s" % gecit
        eski = {self.isler[i][1].ip for i in range(len(self.isler))}
        gorulen = set()
        for i, yeni in isler:
            c = self.isler[i][1]
            if not ipd.ip_gecerli(yeni):
                return "%s için yeni IP geçersiz: '%s'" % (c.ip, yeni)
            if yeni == gecit:
                return "%s ağ geçidiyle aynı olamaz." % yeni
            if yeni in gorulen:
                return "%s birden fazla cihaza verilmiş." % yeni
            if yeni in self.dolu or (yeni in eski and yeni != c.ip):
                return "%s listedeki başka bir cihaz tarafından kullanılıyor." % yeni
            if not ipd.ayni_agda(yeni, gecit, maske):
                return "%s, %s ağ geçidiyle aynı ağda değil (maske %s)." % (yeni, gecit, maske)
            gorulen.add(yeni)
        return None

    def uygula(self):
        isler = []
        for i in self._secili():
            yeni = self.tablo.item(i, D_YENI).text().strip()
            if yeni != self.isler[i][1].ip:
                isler.append((i, yeni))
        if not isler:
            ortak.bilgi(self, "Değişiklik yok", "Yeni IP'ler mevcut IP'lerle aynı.")
            return
        hata = self._dogrula(isler)
        if hata:
            ortak.uyari(self, "Kontrol edin", hata)
            return
        ozet = "\n".join("  %s  →  %s" % (self.isler[i][1].ip, y) for i, y in isler[:12])
        if len(isler) > 12:
            ozet += "\n  ... (+%d)" % (len(isler) - 12)
        if not ortak.soru(self, "IP değiştirilsin mi?",
                          "%d cihazın IP adresi değişecek:\n\n%s\n\nMaske %s, ağ geçidi %s. Devam edilsin mi?"
                          % (len(isler), ozet, self.maske.text().strip(), self.gecit.text().strip())):
            return
        is_listesi = []
        for i, yeni in isler:
            _s, c, kadi, sifre = self.isler[i]
            if not sifre:
                self._durum(i, "Şifre yok: Cihazlar sayfasında şifre girin", tema.KIRMIZI)
                continue
            self._durum(i, "Sırada", tema.METIN_SOLUK)
            is_listesi.append((i, c, kadi, sifre, yeni))
        if not is_listesi:
            return
        self._mesgul(True)
        isci = _IpIscisi(is_listesi, self.maske.text().strip(), self.gecit.text().strip(),
                         self.ping_kontrol.isChecked())
        isci.adim.connect(self._durum)
        isci.degisti.connect(self._degisti)
        isci.bitti.connect(self._bitti)
        isci.hata.connect(lambda h: (self._mesgul(False), ortak.uyari(self, "Hata", h)))
        self._isci = isci
        isciler.baslat(self, isci)

    def _degisti(self, i, yeni):
        c = self.isler[i][1]
        self.degisenler[self.isler[i][0]] = (yeni, self.maske.text().strip(),
                                             self.gecit.text().strip())
        c.ip, c.maske, c.gecit = yeni, self.maske.text().strip(), self.gecit.text().strip()
        self.tablo.item(i, D_ESKI).setText(yeni)
        self.tablo.item(i, D_SEC).setCheckState(Qt.Unchecked)

    def _bitti(self, basarili):
        self._mesgul(False)
        self.uygula_btn.setText("Tekrar Uygula")

    def _mesgul(self, durum):
        self._calisiyor = durum
        for w in (self.uygula_btn, self.doldur_btn, self.baslangic, self.maske, self.gecit,
                  self.ping_kontrol):
            w.setEnabled(not durum)
        self.kapat_btn.setText("Bekleyin..." if durum else "Kapat")
        self.kapat_btn.setEnabled(not durum)

    def closeEvent(self, olay):
        if self._calisiyor:
            olay.ignore()
            return
        super().closeEvent(olay)

    def reject(self):
        if not self._calisiyor:
            super().reject()
