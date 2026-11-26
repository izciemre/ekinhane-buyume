"""Ayarlar: kamera şifreleri, ortam kontrolü, veri klasörü."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QFormLayout, QHBoxLayout, QHeaderView, QLabel,
                               QScrollArea, QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from .. import SURUM, baslangic, yedekleme, yollar
from . import isciler, ortak, tema


class AyarlarSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        dis = QVBoxLayout(self)
        dis.setContentsMargins(0, 0, 0, 0)
        kaydirma = QScrollArea()
        kaydirma.setWidgetResizable(True)
        dis.addWidget(kaydirma)
        sayfa, d = ortak.sayfa_iskeleti("Ayarlar", "Kamera şifreleri, sistem kontrolü, sistem "
                                                   "tepsisi ve veri klasörü.")
        kaydirma.setWidget(sayfa)

        # ---------------- kamera şifreleri
        kam_kart, kd = ortak.kart(
            "Kamera şifreleri (Dahua CSV için)",
            "Dahua cihazlar kamera şifresini vermez. Buraya girilen şifreler, NVR'a geri "
            "yüklenebilen RemoteConfig CSV dosyasının 'Password' sütununa yazılır. IP'ye özel "
            "şifre yoksa varsayılan kullanılır.")
        vf = QFormLayout()
        vf.setLabelAlignment(Qt.AlignRight)
        self.kam_varsayilan = ortak.sifre_kutusu("Tüm kameralar için ortak şifre")
        vf.addRow("Varsayılan şifre", self.kam_varsayilan)
        kd.addLayout(vf)
        self.kam_tablo = QTableWidget(0, 2)
        self.kam_tablo.setHorizontalHeaderLabels(["Kamera IP adresi", "Şifre"])
        self.kam_tablo.verticalHeader().hide()
        self.kam_tablo.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.kam_tablo.setItemDelegateForColumn(1, ortak.SifreDelegesi(self.kam_tablo, ""))
        self.kam_tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.kam_tablo.setMinimumHeight(130)
        self.kam_tablo.verticalHeader().setDefaultSectionSize(30)
        kd.addWidget(self.kam_tablo)
        kb = QHBoxLayout()
        ekle = ortak.buton("Satır Ekle", "ekle")
        sil = ortak.buton("Seçileni Sil", "sil", "tehlike")
        kaydet = ortak.buton("Kaydet", None, "birincil")
        kb.addWidget(ekle)
        kb.addWidget(sil)
        kb.addStretch(1)
        kb.addWidget(kaydet)
        kd.addLayout(kb)
        ekle.clicked.connect(self._kam_ekle)
        sil.clicked.connect(lambda: [self.kam_tablo.removeRow(r.row()) for r in sorted(
            self.kam_tablo.selectionModel().selectedRows(), key=lambda r: -r.row())])
        kaydet.clicked.connect(self._kam_kaydet)
        d.addWidget(kam_kart)

        # ---------------- ortam kontrolü
        ortam_kart, self.ortam_d = ortak.kart("Sistem kontrolü")
        self.ortam_liste = QVBoxLayout()
        self.ortam_liste.setSpacing(6)
        self.ortam_d.addLayout(self.ortam_liste)
        ob = QHBoxLayout()
        yeniden = ortak.buton("Yeniden Kontrol Et", "yenile")
        yeniden.clicked.connect(self.ortam_kontrol)
        ob.addWidget(yeniden)
        ob.addStretch(1)
        self.ortam_d.addLayout(ob)
        d.addWidget(ortam_kart)

        # ---------------- yedek saklama (otomatik temizlik)
        sak_kart, skd = ortak.kart(
            "Yedek saklama (otomatik temizlik)",
            "Disk dolmasın diye her cihazın eski yedekleri otomatik silinebilir. 0 = sınırsız "
            "(silme yok). İki kural birlikte uygulanır; yeni yedek alındığında çalışır.")
        sform = QFormLayout()
        sform.setLabelAlignment(Qt.AlignRight)
        self.sak_adet = QSpinBox()
        self.sak_adet.setRange(0, 999)
        self.sak_adet.setSpecialValueText("Sınırsız")
        self.sak_adet.setSuffix(" yedek")
        self.sak_gun = QSpinBox()
        self.sak_gun.setRange(0, 3650)
        self.sak_gun.setSpecialValueText("Sınırsız")
        self.sak_gun.setSuffix(" gün")
        sform.addRow("Her cihazda en çok", self.sak_adet)
        sform.addRow("Bundan eskiyi sil", self.sak_gun)
        skd.addLayout(sform)
        sb = QHBoxLayout()
        sb.addStretch(1)
        sak_kaydet = ortak.buton("Kaydet", None, "birincil")
        sak_kaydet.clicked.connect(self._saklama_kaydet)
        sb.addWidget(sak_kaydet)
        skd.addLayout(sb)
        d.addWidget(sak_kart)

        # ---------------- sistem tepsisi / başlangıç
        t_kart, tkd = ortak.kart(
            "Sistem tepsisi ve başlangıç",
            "Program saatin yanındaki bildirim alanında (sistem tepsisi) çalışır; otomatik yedek "
            "bitince bildirim gösterir. Otomatik yedeğin alındığı bilgisayarda açık bırakılması "
            "önerilir.")
        self.tepsi_kutu = QCheckBox("Pencere kapatılınca sistem tepsisinde çalışmaya devam et")
        self.baslat_kutu = QCheckBox("Windows açılınca otomatik başlat (sistem tepsisinde)")
        if not baslangic.destekleniyor():
            self.baslat_kutu.setEnabled(False)
            self.baslat_kutu.setToolTip("Yalnızca kurulu (.exe) sürümde Windows'ta kullanılabilir")
        self.tepsi_kutu.toggled.connect(self._tepsi_degisti)
        self.baslat_kutu.toggled.connect(self._baslat_degisti)
        tkd.addWidget(self.tepsi_kutu)
        tkd.addWidget(self.baslat_kutu)
        d.insertWidget(1, t_kart)  # sayfanın en üstünde (başlıktan hemen sonra)

        # ---------------- klasör / hakkında
        k_kart, kkd = ortak.kart("Veri klasörü")
        self.klasor_etiket = QLabel(yollar.veri_klasoru())
        self.klasor_etiket.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.klasor_etiket.setWordWrap(True)
        kkd.addWidget(self.klasor_etiket)
        not_ = QLabel("Yedekler, ayarlar ve hata kaydı (hata_kaydi.log) burada tutulur. Programı "
                      "başka bir klasöre taşırsanız ayarları da birlikte taşıyın.")
        not_.setObjectName("soluk")
        not_.setWordWrap(True)
        kkd.addWidget(not_)
        kb2 = QHBoxLayout()
        ac = ortak.buton("Klasörü Aç", "klasor")
        log_btn = ortak.buton("Hata Kaydını Aç", "islem")
        ac.clicked.connect(lambda: ortak.dosya_ac(yollar.veri_klasoru()))
        log_btn.clicked.connect(lambda: ortak.dosya_ac(yollar.log_dosyasi()) or
                                ortak.bilgi(self, "Hata kaydı", "Henüz kayıt yok."))
        kb2.addWidget(ac)
        kb2.addWidget(log_btn)
        kb2.addStretch(1)
        surum = QLabel("NVR Yedekleme v%s" % SURUM)
        surum.setObjectName("soluk")
        kb2.addWidget(surum)
        kkd.addLayout(kb2)
        d.addWidget(k_kart)
        d.addStretch(1)

    # ------------------------------------------------------------------
    def yenile(self):
        sifreler = yedekleme.kamera_sifreleri_yukle()
        self.kam_varsayilan.setText(sifreler.get("varsayilan", ""))
        digerleri = [(ip, s) for ip, s in sifreler.items() if ip != "varsayilan"]
        self.kam_tablo.setRowCount(len(digerleri))
        for i, (ip, s) in enumerate(digerleri):
            self.kam_tablo.setItem(i, 0, QTableWidgetItem(ip))
            self.kam_tablo.setItem(i, 1, QTableWidgetItem(s))
        for kutu, deger in ((self.tepsi_kutu, yedekleme.tepsi_ayari()["kapatinca_tepside"]),
                            (self.baslat_kutu, baslangic.acik_mi())):
            kutu.blockSignals(True)
            kutu.setChecked(bool(deger))
            kutu.blockSignals(False)
        sak = yedekleme.saklama_ayari()
        self.sak_adet.setValue(sak["adet"])
        self.sak_gun.setValue(sak["gun"])
        self.ortam_kontrol()

    def _tepsi_degisti(self, acik):
        yedekleme.tepsi_kaydet(kapatinca_tepside=bool(acik))
        if hasattr(self.window(), "durum_yaz"):
            self.window().durum_yaz("Pencere kapatılınca program %s." % (
                "sistem tepsisinde çalışmaya devam edecek" if acik else "tamamen kapanacak"))

    def _baslat_degisti(self, acik):
        if not baslangic.ayarla(acik):
            ortak.uyari(self, "Değiştirilemedi", "Windows başlangıç ayarı değiştirilemedi.")
            self.baslat_kutu.blockSignals(True)
            self.baslat_kutu.setChecked(baslangic.acik_mi())
            self.baslat_kutu.blockSignals(False)
        elif hasattr(self.window(), "durum_yaz"):
            self.window().durum_yaz("Windows açılınca otomatik başlatma %s." % (
                "açıldı" if acik else "kapatıldı"))

    def _saklama_kaydet(self):
        yedekleme.saklama_kaydet(self.sak_adet.value(), self.sak_gun.value())
        if self.sak_adet.value() == 0 and self.sak_gun.value() == 0:
            mesaj = "Otomatik temizlik kapatıldı (tüm yedekler saklanır)."
        else:
            parcalar = []
            if self.sak_adet.value():
                parcalar.append("en çok %d yedek" % self.sak_adet.value())
            if self.sak_gun.value():
                parcalar.append("%d günden eskiyi sil" % self.sak_gun.value())
            mesaj = "Kaydedildi: " + ", ".join(parcalar) + ".\nBundan sonraki yedeklemelerde uygulanır."
        ortak.bilgi(self, "Yedek saklama", mesaj)

    def ortam_kontrol(self):
        while self.ortam_liste.count():
            oge = self.ortam_liste.takeAt(0)
            if oge.layout():
                while oge.layout().count():
                    w = oge.layout().takeAt(0).widget()
                    if w:
                        w.deleteLater()
            elif oge.widget():
                oge.widget().deleteLater()
        bekliyor = QLabel("Kontrol ediliyor...")
        bekliyor.setObjectName("soluk")
        self.ortam_liste.addWidget(bekliyor)
        isci = isciler.FonksiyonIscisi(yedekleme.ortam_kontrol)
        isci.bitti.connect(self._ortam_goster)
        isciler.baslat(self, isci)

    def _ortam_goster(self, sonuclar):
        while self.ortam_liste.count():
            w = self.ortam_liste.takeAt(0).widget()
            if w:
                w.deleteLater()
        for durum, metin in sonuclar:
            renk = {"ok": tema.YESIL, "uyari": tema.SARI, "hata": tema.KIRMIZI}[durum]
            ad = {"ok": "tamam", "uyari": "bekle", "hata": "hata"}[durum]
            satir = QWidget()
            s = QHBoxLayout(satir)
            s.setContentsMargins(0, 0, 0, 0)
            ikon = QLabel()
            ikon.setPixmap(tema.simge(ad, renk, 16).pixmap(16, 16))
            s.addWidget(ikon)
            e = QLabel(metin)
            e.setWordWrap(True)
            s.addWidget(e, 1)
            self.ortam_liste.addWidget(satir)

    def _kam_ekle(self):
        i = self.kam_tablo.rowCount()
        self.kam_tablo.insertRow(i)
        self.kam_tablo.setItem(i, 0, QTableWidgetItem(""))
        self.kam_tablo.setItem(i, 1, QTableWidgetItem(""))
        self.kam_tablo.editItem(self.kam_tablo.item(i, 0))

    def _kam_kaydet(self):
        sifreler = {}
        if self.kam_varsayilan.text():
            sifreler["varsayilan"] = self.kam_varsayilan.text()
        for i in range(self.kam_tablo.rowCount()):
            ip = (self.kam_tablo.item(i, 0).text() if self.kam_tablo.item(i, 0) else "").strip()
            s = self.kam_tablo.item(i, 1).text() if self.kam_tablo.item(i, 1) else ""
            if ip and s:
                sifreler[ip] = s
        yedekleme.kamera_sifreleri_kaydet(sifreler)
        ortak.bilgi(self, "Kaydedildi", "%d kamera şifresi kaydedildi." % len(sifreler))
