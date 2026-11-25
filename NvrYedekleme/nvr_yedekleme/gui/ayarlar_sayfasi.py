"""Ayarlar: mail, kamera şifreleri, ortam kontrolü, veri klasörü."""

import re

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QFormLayout, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QScrollArea, QSpinBox, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from .. import SURUM, yedekleme, yollar
from . import isciler, ortak, tema


class AyarlarSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        dis = QVBoxLayout(self)
        dis.setContentsMargins(0, 0, 0, 0)
        kaydirma = QScrollArea()
        kaydirma.setWidgetResizable(True)
        dis.addWidget(kaydirma)
        sayfa, d = ortak.sayfa_iskeleti("Ayarlar", "Mail bildirimi, kamera şifreleri ve sistem "
                                                   "kontrolü.")
        kaydirma.setWidget(sayfa)

        # ---------------- mail
        mail_kart, md = ortak.kart(
            "Mail bildirimi",
            "Yedek sonucu ve zip dosyaları bu adreslere gönderilir. Önce Brevo API (443) denenir, "
            "olmazsa SMTP; ikisi de olmazsa mail kuyruğa alınır ve sonra tekrar denenir.")
        form = QFormLayout()
        form.setSpacing(9)
        form.setLabelAlignment(Qt.AlignRight)
        self.alicilar = QLineEdit()
        self.alicilar.setPlaceholderText("ornek@firma.com, ikinci@firma.com")
        self.gonderen_ad = QLineEdit()
        self.gonderen_ad.setPlaceholderText("NVR Yedek")
        self.gonderen_adres = QLineEdit()
        self.gonderen_adres.setPlaceholderText("Brevo'da doğrulanmış gönderen adresi")
        self.api = ortak.sifre_kutusu("xkeysib-...")
        form.addRow("Alıcılar", self.alicilar)
        form.addRow("Gönderen adı", self.gonderen_ad)
        form.addRow("Gönderen adresi", self.gonderen_adres)
        form.addRow("Brevo API anahtarı", self.api)
        self.api_not = QLabel("")
        self.api_not.setObjectName("soluk")
        self.api_not.setWordWrap(True)
        form.addRow("", self.api_not)

        smtp_baslik = QLabel("SMTP yedeği (isteğe bağlı)")
        smtp_baslik.setStyleSheet("font-weight:600; color:%s; margin-top:6px;" % tema.MAVI)
        sform = form
        self.smtp_sunucu = QLineEdit()
        self.smtp_sunucu.setPlaceholderText("smtp-relay.brevo.com")
        self.smtp_port = QSpinBox()
        self.smtp_port.setRange(1, 65535)
        self.smtp_port.setValue(587)
        self.smtp_kadi = QLineEdit()
        self.smtp_sifre = ortak.sifre_kutusu()
        sform.addRow("", smtp_baslik)
        sform.addRow("SMTP sunucu", self.smtp_sunucu)
        sform.addRow("SMTP port", self.smtp_port)
        sform.addRow("SMTP kullanıcı", self.smtp_kadi)
        sform.addRow("SMTP şifre", self.smtp_sifre)
        md.addLayout(form)
        mb = QHBoxLayout()
        mb.addStretch(1)
        self.test_btn = ortak.buton("Test Maili Gönder", "mail")
        self.mail_kaydet = ortak.buton("Kaydet", None, "birincil")
        mb.addWidget(self.test_btn)
        mb.addWidget(self.mail_kaydet)
        md.addLayout(mb)
        self.test_btn.clicked.connect(self._test_maili)
        self.mail_kaydet.clicked.connect(self._mail_kaydet)
        d.addWidget(mail_kart)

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
        ayar = yedekleme.mail_ayari_al()
        kullanici = (yedekleme.config_oku().get("mail") or {})
        self.alicilar.setText(", ".join(ayar.get("alicilar", [])))
        self.gonderen_ad.setText(ayar.get("gonderen_ad", ""))
        self.gonderen_adres.setText(ayar.get("gonderen_adres", ""))
        if kullanici.get("api_anahtari"):
            self.api.setText(ayar.get("api_anahtari", ""))
            self.api_not.setText("")
        else:
            self.api.clear()
            self.api_not.setText("Programa gömülü API anahtarı kullanılıyor. Değiştirmek için "
                                 "buraya yeni anahtar girin." if yedekleme.gomulu_mail_var_mi()
                                 else "API anahtarı tanımlı değil — mail gönderilemez.")
        smtp = ayar.get("smtp") or {}
        self.smtp_sunucu.setText(smtp.get("sunucu", ""))
        self.smtp_port.setValue(int(smtp.get("port", 587) or 587))
        self.smtp_kadi.setText(smtp.get("kullanici", ""))
        self.smtp_sifre.setText(smtp.get("sifre", ""))

        sifreler = yedekleme.kamera_sifreleri_yukle()
        self.kam_varsayilan.setText(sifreler.get("varsayilan", ""))
        digerleri = [(ip, s) for ip, s in sifreler.items() if ip != "varsayilan"]
        self.kam_tablo.setRowCount(len(digerleri))
        for i, (ip, s) in enumerate(digerleri):
            self.kam_tablo.setItem(i, 0, QTableWidgetItem(ip))
            self.kam_tablo.setItem(i, 1, QTableWidgetItem(s))
        self.ortam_kontrol()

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

    def _mail_formu(self):
        alicilar = [a for a in re.split(r"[,;\s]+", self.alicilar.text()) if a]
        hatali = [a for a in alicilar + ([self.gonderen_adres.text().strip()]
                                         if self.gonderen_adres.text().strip() else [])
                  if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", a)]
        return {
            "alicilar": alicilar,
            "gonderen_ad": self.gonderen_ad.text().strip(),
            "gonderen_adres": self.gonderen_adres.text().strip(),
            "api_anahtari": self.api.text().strip(),
            "smtp": {"sunucu": self.smtp_sunucu.text().strip(), "port": self.smtp_port.value(),
                     "kullanici": self.smtp_kadi.text().strip(), "sifre": self.smtp_sifre.text()}
            if self.smtp_sunucu.text().strip() else {},
        }, hatali

    def _mail_kaydet(self, sessiz=False):
        ayar, hatali = self._mail_formu()
        if hatali:
            ortak.uyari(self, "Geçersiz adres", "Şu mail adresleri geçersiz:\n  " + "\n  ".join(hatali))
            return False
        yedekleme.mail_ayari_kaydet(ayar)
        if not sessiz:
            ortak.bilgi(self, "Kaydedildi", "Mail ayarları kaydedildi.")
        self.yenile()
        return True

    def _test_maili(self):
        if not self._mail_kaydet(sessiz=True):
            return
        self.test_btn.setEnabled(False)
        self.test_btn.setText("Gönderiliyor...")
        isci = isciler.FonksiyonIscisi(yedekleme.test_maili_gonder)
        isci.bitti.connect(lambda yol: self._test_bitti(True, yol))
        isci.hata.connect(lambda h: self._test_bitti(False, h))
        isciler.baslat(self, isci)

    def _test_bitti(self, basari, ayrinti):
        self.test_btn.setEnabled(True)
        self.test_btn.setText("Test Maili Gönder")
        if basari:
            ortak.bilgi(self, "Test maili", "Test maili gönderildi (%s). Gelen kutunuzu kontrol "
                                            "edin." % ayrinti)
        else:
            ortak.uyari(self, "Gönderilemedi", "%s\n\nİpucu: Brevo'da gönderen adresini "
                                               "doğruladınız mı? API anahtarı doğru mu?" % ayrinti)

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
