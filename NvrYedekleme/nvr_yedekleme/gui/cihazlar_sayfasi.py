"""Cihazlar: ağ taraması, elle IP ekleme, giriş bilgileri, yedeklemeyi başlatma."""

import ipaddress

from PySide6.QtCore import QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QBrush, QColor, QDesktopServices, QIcon
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                               QFormLayout, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QMenu, QProgressBar, QSpinBox, QStackedLayout, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from .. import kesif, yedekleme
from . import ip_dialog, isciler, ortak, ping_penceresi, tema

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
        self.marka.addItems(["Otomatik tespit", "Dahua", "Hikvision", "Milesight (ONVIF)",
                             "Xiongmai / XMEye", "Neutron", "ONVIF (diğer)"])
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
            esle = {"Dahua": "Dahua", "Hikvision": "Hikvision", "Milesight (ONVIF)": "Milesight",
                    "Xiongmai / XMEye": "Xiongmai", "Neutron": "Neutron", "ONVIF (diğer)": "ONVIF"}
            self.sonuc_marka = esle.get(self.marka.currentText(), self.marka.currentText())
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
        return kesif.Cihaz(self.sonuc_marka, self.ip.text().strip(), http_port=self.port.value(),
                           elle_eklendi=True)


class CihazlarSayfasi(QWidget):
    yedekleme_istendi = Signal(str, list, bool)  # firma, [(Cihaz, kadi, sifre)], şifreleri hatırla

    def __init__(self):
        super().__init__()
        self.cihazlar = []  # Cihaz listesi (tablo satırlarıyla aynı sıra)
        sayfa, d = ortak.sayfa_iskeleti(
            "Cihazlar", "Ağdaki Dahua, Hikvision ve Milesight (ONVIF) kayıt cihazlarını bulun, seçin ve "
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
        self.tara_btn.setMinimumWidth(112)
        self.ekle_btn = ortak.buton("IP ile Ekle", "ekle")
        self.sifre_btn = ortak.buton("Toplu Şifre", "kalkan",
                                     ipucu="Seçili her cihaza ayrı kullanıcı adı/şifre girin ve test edin")
        self.sifre_btn.clicked.connect(self.toplu_sifre)
        self.ping_btn = ortak.buton("Ping", "ping",
                                    ipucu="Seçili satırdaki cihaza pencere kapatılana kadar sürekli "
                                          "ping atar (ping -t).\nSatır seçili değilse IP adresi sorar.")
        self.ping_btn.clicked.connect(self.ping_at)
        self.web_btn = ortak.buton("Web'de Aç", "web",
                                   ipucu="Seçili satırdaki cihazın web arayüzünü tarayıcıda açar")
        self.web_btn.clicked.connect(self.webde_ac)
        self.ipdeg_btn = ortak.buton("IP Değiştir", "ag",
                                     ipucu="Tablodan seçili cihaz(lar)ın IP adresini değiştirir.\n"
                                           "Birden çok satır seçerseniz (Ctrl/Shift) sıralı IP verir.")
        self.ipdeg_btn.clicked.connect(self.ip_degistir)
        self.tumu = QCheckBox("Kameraları ve diğer cihazları da göster")
        self.tumu.toggled.connect(self._filtrele)
        self.arama = QLineEdit()
        self.arama.setPlaceholderText("Ara: IP, model, ad...")
        self.arama.setClearButtonEnabled(True)
        self.arama.setMinimumWidth(220)
        self.arama.setMaximumWidth(380)
        self.arama.addAction(tema.simge("ara", tema.METIN_SOLUK, 16), QLineEdit.LeadingPosition)
        self.arama.textChanged.connect(self._filtrele)
        arac.setSpacing(8)
        arac.addWidget(self.tara_btn)
        arac.addWidget(self.ekle_btn)
        arac.addWidget(self.sifre_btn)
        arac.addWidget(self.ping_btn)
        arac.addWidget(self.web_btn)
        arac.addWidget(self.ipdeg_btn)
        arac.addStretch(1)
        arac.addWidget(self.arama, 1)
        d.addLayout(arac)

        self.tarama_cubugu = QProgressBar()
        self.tarama_cubugu.setRange(0, 0)
        self.tarama_cubugu.setFixedHeight(4)
        self.tarama_cubugu.hide()
        d.addWidget(self.tarama_cubugu)

        self.cakisma_banner = ortak.Banner("", "hata")
        self.cakisma_banner.hide()
        d.addWidget(self.cakisma_banner)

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
        for s, gen in [(S_SEC, 34), (S_MARKA, 96), (S_IP, 150), (S_PORT, 56), (S_TUR, 108),
                       (S_KADI, 96), (S_SIFRE, 96)]:
            bas.setSectionResizeMode(s, QHeaderView.Fixed)
            self.tablo.setColumnWidth(s, gen)
        self._esnek = ortak.EsnekSutunlar(self.tablo, {S_MODEL: 175, S_AD: 130, S_SN: 180})
        self.tablo.verticalHeader().setDefaultSectionSize(36)
        self.tablo.itemChanged.connect(self._secim_degisti)
        self.tablo.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tablo.customContextMenuRequested.connect(self._sag_tik)
        self.yigin.addWidget(bos_kap)
        self.yigin.addWidget(self.tablo)
        d.addWidget(yigin_kap, 1)

        # --- alt çubuk
        alt = QHBoxLayout()
        self.tumunu_sec = QCheckBox("Tümünü seç")
        self.tumunu_sec.toggled.connect(self._tumunu_sec)
        self.hatirla = QCheckBox("Şifreleri hatırla")
        self.hatirla.setChecked(True)
        self.hatirla.setToolTip("Girdiğiniz şifreleri bu bilgisayara özel şifreleyerek saklar;\n"
                                "sonraki taramada otomatik dolu gelir (Windows DPAPI).")
        self.secim_etiket = QLabel("")
        self.secim_etiket.setObjectName("soluk")
        self.yedekle_btn = ortak.buton("Seçilenleri Yedekle", "yedek", "birincil")
        self.yedekle_btn.setMinimumWidth(190)
        self.yedekle_btn.setIconSize(QSize(16, 16))
        self.yedekle_btn.setEnabled(False)
        alt.addWidget(self.tumunu_sec)
        alt.addSpacing(16)
        alt.addWidget(self.tumu)
        alt.addSpacing(16)
        alt.addWidget(self.secim_etiket)
        alt.addStretch(1)
        alt.addWidget(self.hatirla)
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
        for i, c in enumerate(self.cihazlar):  # aynı cihaz (MAC/seri no) varsa güncelle
            if c.anahtar == cihaz.anahtar or (c.ip == cihaz.ip and "ip:" in (c.anahtar[:3],
                                                                             cihaz.anahtar[:3])):
                self.cihazlar[i] = cihaz
                self._satir_yaz(i, cihaz, secili)
                return
        self.cihazlar.append(cihaz)
        self.tablo.insertRow(self.tablo.rowCount())
        self._satir_yaz(self.tablo.rowCount() - 1, cihaz, secili)

    def _satir_yaz(self, satir, cihaz, secili=None):
        self.tablo.blockSignals(True)
        kayit = cihaz.kayit_cihazi or cihaz.elle_eklendi  # elle eklenen = kayıt cihazı varsayılır
        sec = QTableWidgetItem()
        sec.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable | Qt.ItemIsSelectable)
        sec.setCheckState(Qt.Checked if (kayit if secili is None else secili) else Qt.Unchecked)
        self.tablo.setItem(satir, S_SEC, sec)
        marka = self._hucre(cihaz.marka)
        marka.setForeground(QColor(tema.marka_rengi(cihaz.marka)))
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
            # Şifre defterinde kayıtlıysa kullanıcı adı/şifreyi otomatik doldur
            kadi, sifre = yedekleme.cihaz_kimligi_al(cihaz)
            k_hucre = self._hucre(kadi or "", True)
            s_hucre = self._hucre(sifre or "", True)
            if sifre:
                ipucu = "Kayıtlı giriş bilgisi otomatik dolduruldu (değiştirebilirsiniz)"
                k_hucre.setToolTip(ipucu)
                s_hucre.setToolTip(ipucu)
                ip_hucre = self.tablo.item(satir, S_IP)
                ip_hucre.setIcon(tema.simge("kalkan", tema.YESIL, 13))
                ip_hucre.setToolTip("Bu cihazın şifresi hatırlanıyor")
            self.tablo.setItem(satir, S_KADI, k_hucre)
            self.tablo.setItem(satir, S_SIFRE, s_hucre)
        self.tablo.blockSignals(False)
        self._filtrele()
        self._secim_degisti()
        self.cakismalari_isaretle()

    def cakismalari_isaretle(self):
        """Aynı IP'yi kullanan cihazları (ve bu bilgisayarın IP'sini) kırmızı gösterir."""
        if not hasattr(self, "_yerel_ipler"):
            self._yerel_ipler = kesif.yerel_ipler()
        sayac = {}
        for c in self.cihazlar:
            sayac[c.ip] = sayac.get(c.ip, 0) + 1
        cakisan = {}
        for c in self.cihazlar:
            if sayac[c.ip] > 1:
                cakisan[c.ip] = "%d cihaz" % sayac[c.ip]
            elif c.ip in self._yerel_ipler:
                cakisan[c.ip] = "bu bilgisayarın IP'si"
        self.tablo.blockSignals(True)
        zemin = QBrush(QColor(tema.KIRMIZI_ACIK))
        for satir, c in enumerate(self.cihazlar):
            neden = cakisan.get(c.ip)
            for sutun in range(self.tablo.columnCount()):
                h = self.tablo.item(satir, sutun)
                if h:
                    h.setBackground(zemin if neden else QBrush())
            ip_h = self.tablo.item(satir, S_IP)
            if ip_h is None:
                continue
            f = ip_h.font()
            f.setBold(bool(neden))
            ip_h.setFont(f)
            ip_h.setForeground(QColor(tema.KIRMIZI) if neden else QBrush())
            if neden:
                ip_h.setIcon(tema.simge("hata", tema.KIRMIZI, 13))
                ip_h.setToolTip("IP çakışması: %s" % neden)
            elif ip_h.toolTip().startswith("IP çakışması"):
                ip_h.setIcon(QIcon())
                ip_h.setToolTip("")
        self.tablo.blockSignals(False)
        if cakisan:
            self.cakisma_banner.etiket.setText(
                "<b>IP çakışması:</b> %s — kırmızı satıra sağ tıklayıp IP'yi değiştirin."
                % ", ".join("%s (%s)" % (ip, n) for ip, n in sorted(cakisan.items())))
        self.cakisma_banner.setVisible(bool(cakisan))

    def _filtrele(self):
        aranan = self.arama.text().strip().lower()
        gorunen = 0
        for satir, c in enumerate(self.cihazlar):
            kayit = c.kayit_cihazi or c.elle_eklendi
            metin = " ".join([c.ip, c.model, c.ad, c.sn, c.marka]).lower()
            gizle = (not self.tumu.isChecked() and not kayit) or (aranan and aranan not in metin)
            self.tablo.setRowHidden(satir, bool(gizle))
            gorunen += 0 if gizle else 1
        diger = sum(1 for c in self.cihazlar if not (c.kayit_cihazi or c.elle_eklendi))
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
        self._yerel_ipler = kesif.yerel_ipler()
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

    def _aktif_satir(self):
        """İmlecin / seçimin olduğu görünür satır (yoksa None)."""
        s = self.tablo.currentRow()
        if s < 0 or self.tablo.isRowHidden(s) or s >= len(self.cihazlar):
            secili = [i.row() for i in self.tablo.selectionModel().selectedRows()
                      if not self.tablo.isRowHidden(i.row())]
            s = secili[0] if secili else -1
        return s if 0 <= s < len(self.cihazlar) else None

    def _port(self, satir):
        try:
            return int(self.tablo.item(satir, S_PORT).text() or 80)
        except (ValueError, AttributeError):
            return 80

    def ping_at(self, satir=None):
        satir = self._aktif_satir() if satir is None or isinstance(satir, bool) else satir
        if satir is None:
            ping_penceresi.ping_ac(self)
            return
        c = self.cihazlar[satir]
        baslik = " · ".join(x for x in (c.marka, c.model or c.sinif, c.ad) if x)
        ping_penceresi.ping_ac(self, c.ip, baslik)

    def webde_ac(self, satir=None):
        satir = self._aktif_satir() if satir is None or isinstance(satir, bool) else satir
        if satir is None:
            ortak.uyari(self, "Cihaz seçilmedi", "Web arayüzünü açmak için tablodan bir cihaz seçin.")
            return
        c = self.cihazlar[satir]
        port = self._port(satir)
        if port == 443:
            adres = "https://%s" % c.ip
        elif port == 80:
            adres = "http://%s" % c.ip
        else:
            adres = "http://%s:%d" % (c.ip, port)
        QDesktopServices.openUrl(QUrl(adres))
        if hasattr(self.window(), "durum_yaz"):
            self.window().durum_yaz("Tarayıcıda açıldı: %s" % adres)

    def _sag_tik(self, konum):
        satir = self.tablo.rowAt(konum.y())
        if satir < 0 or satir >= len(self.cihazlar):
            return
        if satir not in self._secili_satirlar_tablo():
            self.tablo.selectRow(satir)
        c = self.cihazlar[satir]
        menu = QMenu(self)
        menu.addAction(tema.simge("ping", tema.MAVI, 16), "Ping at (sürekli)  —  %s" % c.ip,
                       lambda: self.ping_at(satir))
        menu.addAction(tema.simge("web", tema.MAVI, 16), "Web'de aç",
                       lambda: self.webde_ac(satir))
        menu.addSeparator()
        secili = self._secili_satirlar_tablo()
        if len(secili) > 1 and satir in secili:
            menu.addAction(tema.simge("ag", tema.MAVI, 16),
                           "Seçili %d cihaza sıralı IP ver" % len(secili),
                           lambda: self.ip_degistir(secili))
        else:
            menu.addAction(tema.simge("ag", tema.MAVI, 16), "IP adresini değiştir",
                           lambda: self.ip_degistir([satir]))
        menu.exec(self.tablo.viewport().mapToGlobal(konum))

    def _secili_satirlar_tablo(self):
        """Tabloda (Ctrl/Shift ile) vurgulanmış görünür satırlar, tablo sırasıyla."""
        return sorted({i.row() for i in self.tablo.selectionModel().selectedRows()
                       if not self.tablo.isRowHidden(i.row()) and i.row() < len(self.cihazlar)})

    def _kimlik(self, satir):
        kadi = self.tablo.item(satir, S_KADI).text().strip() or self.kadi.text().strip() or "admin"
        sifre = self.tablo.item(satir, S_SIFRE).text() or self.sifre.text()
        return kadi, sifre

    def ip_degistir(self, satirlar=None):
        if not satirlar or isinstance(satirlar, bool):
            satirlar = self._secili_satirlar_tablo()
            if not satirlar and self._aktif_satir() is not None:
                satirlar = [self._aktif_satir()]
        if not satirlar:
            ortak.uyari(self, "Cihaz seçilmedi",
                        "IP'sini değiştirmek istediğiniz cihazı tablodan seçin.\nSıralı IP vermek için "
                        "Ctrl veya Shift ile birden çok satır seçin.")
            return
        isler = []
        for s in satirlar:
            c = self.cihazlar[s]
            c.http_port = self._port(s)
            kadi, sifre = self._kimlik(s)
            isler.append((s, c, kadi, sifre))
        secilenler = {id(c) for _s, c, _k, _p in isler}
        dolu = {c.ip for c in self.cihazlar if id(c) not in secilenler}
        dolu |= getattr(self, "_yerel_ipler", set()) or kesif.yerel_ipler()
        dlg = ip_dialog.IpDegistirDialog(isler, dolu, self)
        dlg.exec()
        if dlg.degisenler:
            self.tablo.blockSignals(True)
            for s in dlg.degisenler:
                self.tablo.item(s, S_IP).setText(self.cihazlar[s].ip)
            self.tablo.blockSignals(False)
            self.cakismalari_isaretle()
            if hasattr(self.window(), "durum_yaz"):
                self.window().durum_yaz("%d cihazın IP adresi değiştirildi." % len(dlg.degisenler))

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
            if ortak.soru(self, "Şifre gerekli",
                          "Şu cihazlar için şifre yok:\n  %s\n\nHer cihaza ayrı şifre girmek için "
                          "'Toplu Şifre' penceresini açayım mı?\n(Hayır derseniz üstteki ortak "
                          "şifre / tablo hücresini kullanabilirsiniz.)" % "\n  ".join(sifresiz)):
                self.toplu_sifre()
            else:
                self.sifre.setFocus()
            return
        self.yedekleme_istendi.emit(self.firma.text().strip(), secimler, self.hatirla.isChecked())

    def toplu_sifre(self):
        """Seçili (yoksa görünen) cihazların kullanıcı adı/şifresini tek pencerede gir + test et."""
        satirlar = self.secili_satirlar() or [s for s in range(self.tablo.rowCount())
                                              if not self.tablo.isRowHidden(s)]
        if not satirlar:
            ortak.uyari(self, "Cihaz yok", "Önce ağı tarayın veya IP ile cihaz ekleyin.")
            return
        cihazlar = []
        for s in satirlar:
            c = self.cihazlar[s]
            try:
                c.http_port = int(self.tablo.item(s, S_PORT).text() or 80)
            except ValueError:
                c.http_port = 80
            cihazlar.append((s, c, self.tablo.item(s, S_KADI).text().strip() or "admin",
                             self.tablo.item(s, S_SIFRE).text()))
        dlg = TopluSifreDialog(cihazlar, self.kadi.text().strip() or "admin", self)
        if dlg.exec() == QDialog.Accepted:
            self.tablo.blockSignals(True)
            for s, kadi, sifre in dlg.sonuclar():
                self.tablo.item(s, S_KADI).setText(kadi)
                self.tablo.item(s, S_SIFRE).setText(sifre)
                self.tablo.item(s, S_SEC).setCheckState(Qt.Checked if sifre else Qt.Unchecked)
            self.tablo.blockSignals(False)
            self._secim_degisti()

    def mesgul(self, durum):
        for w in (self.tara_btn, self.ekle_btn, self.sifre_btn, self.yedekle_btn):
            w.setEnabled(not durum)
        if not durum:
            self._secim_degisti()

    def otomatik_tarama(self):
        QTimer.singleShot(400, self.tara)


class TopluSifreDialog(QDialog):
    """Birden çok cihaza ayrı kullanıcı adı/şifre girme + cihazda doğrulama penceresi."""

    D_IP, D_MARKA, D_KADI, D_SIFRE, D_DURUM = range(5)

    def __init__(self, cihazlar, varsayilan_kadi, ebeveyn=None):
        super().__init__(ebeveyn)
        self.cihazlar = cihazlar  # [(satir_idx, Cihaz, kadi, sifre)]
        self.setWindowTitle("Toplu şifre girişi")
        self.setMinimumSize(720, 420)
        d = QVBoxLayout(self)
        d.setContentsMargins(18, 16, 18, 14)
        bilgi = QLabel("Her cihaz farklı şifreye sahipse buradan ayrı ayrı girin. 'Tümünü Test Et' "
                       "ile şifreleri cihaza bağlanarak doğrulayabilirsiniz. Doğru girişler "
                       "yedeklemede kullanılır ve (açıksa) hatırlanır.")
        bilgi.setWordWrap(True)
        bilgi.setObjectName("soluk")
        d.addWidget(bilgi)

        self.tablo = QTableWidget(len(cihazlar), 5)
        self.tablo.setHorizontalHeaderLabels(["IP Adresi", "Marka", "Kullanıcı", "Şifre", "Durum"])
        self.tablo.verticalHeader().hide()
        self.tablo.setShowGrid(False)
        self.tablo.setAlternatingRowColors(True)
        self.tablo.verticalHeader().setDefaultSectionSize(34)
        self.tablo.setItemDelegateForColumn(self.D_SIFRE, ortak.SifreDelegesi(self.tablo, ""))
        bas = self.tablo.horizontalHeader()
        bas.setHighlightSections(False)
        for s, g in [(self.D_IP, 130), (self.D_MARKA, 90), (self.D_KADI, 120), (self.D_SIFRE, 140)]:
            bas.setSectionResizeMode(s, QHeaderView.Fixed)
            self.tablo.setColumnWidth(s, g)
        bas.setSectionResizeMode(self.D_DURUM, QHeaderView.Stretch)
        for i, (_s, c, kadi, sifre) in enumerate(cihazlar):
            # Kayıtlı şifre varsa öner
            k_kay, s_kay = yedekleme.cihaz_kimligi_al(c)
            ip = QTableWidgetItem(c.ip)
            ip.setFlags(Qt.ItemIsEnabled)
            marka = QTableWidgetItem(c.marka)
            marka.setFlags(Qt.ItemIsEnabled)
            marka.setForeground(QColor(tema.marka_rengi(c.marka)))
            self.tablo.setItem(i, self.D_IP, ip)
            self.tablo.setItem(i, self.D_MARKA, marka)
            self.tablo.setItem(i, self.D_KADI, QTableWidgetItem(kadi or k_kay or varsayilan_kadi))
            self.tablo.setItem(i, self.D_SIFRE, QTableWidgetItem(sifre or s_kay or ""))
            durum = QTableWidgetItem("—")
            durum.setFlags(Qt.ItemIsEnabled)
            durum.setForeground(QColor(tema.METIN_SOLUK))
            self.tablo.setItem(i, self.D_DURUM, durum)
        d.addWidget(self.tablo, 1)

        alt = QHBoxLayout()
        self.ortak_kadi = QLineEdit()
        self.ortak_kadi.setPlaceholderText("admin")
        self.ortak_kadi.setMaximumWidth(120)
        ortak_kadi_btn = ortak.buton("Kullanıcıyı tümüne uygula")
        ortak_kadi_btn.clicked.connect(self._kadi_uygula)
        self.test_btn = ortak.buton("Tümünü Test Et", "yenile", "birincil")
        self.test_btn.clicked.connect(self._tumunu_test)
        alt.addWidget(QLabel("Ortak kullanıcı:"))
        alt.addWidget(self.ortak_kadi)
        alt.addWidget(ortak_kadi_btn)
        alt.addStretch(1)
        alt.addWidget(self.test_btn)
        d.addLayout(alt)

        dugmeler = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        dugmeler.button(QDialogButtonBox.Ok).setText("Uygula")
        dugmeler.button(QDialogButtonBox.Ok).setObjectName("birincil")
        dugmeler.button(QDialogButtonBox.Cancel).setText("Vazgeç")
        dugmeler.accepted.connect(self.accept)
        dugmeler.rejected.connect(self.reject)
        d.addWidget(dugmeler)
        self._test_sirasi = []

    def _kadi_uygula(self):
        kadi = self.ortak_kadi.text().strip() or "admin"
        for i in range(self.tablo.rowCount()):
            self.tablo.item(i, self.D_KADI).setText(kadi)

    def _durum_yaz(self, i, metin, renk):
        h = self.tablo.item(i, self.D_DURUM)
        h.setText(metin)
        h.setForeground(QColor(renk))

    def _tumunu_test(self):
        self.test_btn.setEnabled(False)
        self.test_btn.setText("Test ediliyor...")
        self._test_sirasi = list(range(self.tablo.rowCount()))
        self._sonraki_test()

    def _sonraki_test(self):
        if not self._test_sirasi:
            self.test_btn.setEnabled(True)
            self.test_btn.setText("Tümünü Test Et")
            return
        i = self._test_sirasi.pop(0)
        c = self.cihazlar[i][1]
        kadi = self.tablo.item(i, self.D_KADI).text().strip() or "admin"
        sifre = self.tablo.item(i, self.D_SIFRE).text()
        if not sifre:
            self._durum_yaz(i, "şifre boş", tema.METIN_SOLUK)
            self._sonraki_test()
            return
        self._durum_yaz(i, "test ediliyor...", tema.VURGU)
        isci = isciler.FonksiyonIscisi(yedekleme.kimlik_dogrula, c, kadi, sifre)
        isci.bitti.connect(lambda sonuc, i=i: self._test_bitti(i, sonuc))
        isci.hata.connect(lambda h, i=i: (self._durum_yaz(i, "hata", tema.KIRMIZI),
                                          self._sonraki_test()))
        isciler.baslat(self, isci)

    def _test_bitti(self, i, sonuc):
        basari, mesaj = sonuc
        self._durum_yaz(i, mesaj, tema.YESIL if basari else tema.KIRMIZI)
        self.tablo.item(i, self.D_DURUM).setIcon(
            tema.simge("tamam" if basari else "hata", tema.YESIL if basari else tema.KIRMIZI, 14))
        self._sonraki_test()

    def sonuclar(self):
        return [(self.cihazlar[i][0], self.tablo.item(i, self.D_KADI).text().strip() or "admin",
                 self.tablo.item(i, self.D_SIFRE).text()) for i in range(self.tablo.rowCount())]
