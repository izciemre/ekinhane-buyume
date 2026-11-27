"""Ayarlar: kamera şifreleri, ortam kontrolü, veri klasörü."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QFormLayout, QGridLayout,
                               QLineEdit, QHBoxLayout, QHeaderView, QLabel,
                               QScrollArea, QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from .. import SURUM, baslangic, mail_gonder, yedekleme, yollar
from . import isciler, ortak, tema


class AyarlarSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        dis = QVBoxLayout(self)
        dis.setContentsMargins(0, 0, 0, 0)
        kaydirma = QScrollArea()
        kaydirma.setWidgetResizable(True)
        dis.addWidget(kaydirma)
        sayfa, d = ortak.sayfa_iskeleti("Ayarlar", "Sistem tepsisi, mail bildirimi, kamera "
                                                   "şifreleri ve veri klasörü.")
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
        d.insertWidget(2, self._mail_karti())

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
        self._mail_yukle()
        sak = yedekleme.saklama_ayari()
        self.sak_adet.setValue(sak["adet"])
        self.sak_gun.setValue(sak["gun"])
        self.ortam_kontrol()

    # ------------------------------------------------------------------ mail
    def _mail_karti(self):
        kart, md = ortak.kart(
            "Mail bildirimi",
            "Otomatik yedek bitince sonuç özeti ve her cihazın yedek zip dosyası (Excel/PDF rapor, "
            "ham ayarlar, kamera listesi) bu adreslere gönderilir. Gönderilemezse saklanır ve "
            "sonra tekrar denenir.")
        self.mail_acik = QCheckBox("Mail bildirimini aç")
        md.addWidget(self.mail_acik)

        izgara = QGridLayout()
        izgara.setHorizontalSpacing(12)
        izgara.setVerticalSpacing(4)

        def alan(satir, sutun, etiket, w, genislik=1):
            e = QLabel(etiket)
            e.setObjectName("soluk")
            izgara.addWidget(e, satir, sutun, 1, genislik)
            izgara.addWidget(w, satir + 1, sutun, 1, genislik)

        self.mail_hazir = QComboBox()
        self.mail_hazir.addItems([h[0] for h in mail_gonder.HAZIR])
        self.mail_kadi = QLineEdit()
        self.mail_kadi.setPlaceholderText("ornek@firma.com.tr")
        self.mail_sifre = ortak.sifre_kutusu("Mail şifresi / uygulama şifresi")
        alan(0, 0, "Hesap türü", self.mail_hazir)
        alan(0, 1, "Gönderen mail adresi (giriş)", self.mail_kadi)
        alan(0, 2, "Şifre", self.mail_sifre)
        self.mail_sunucu = QLineEdit()
        self.mail_sunucu.setPlaceholderText("mail.firma.com.tr")
        self.mail_port = QSpinBox()
        self.mail_port.setRange(1, 65535)
        self.mail_guvenlik = QComboBox()
        for kod, ad in mail_gonder.GUVENLIK:
            self.mail_guvenlik.addItem(ad, kod)
        alan(2, 0, "SMTP sunucusu", self.mail_sunucu)
        alan(2, 1, "Port", self.mail_port)
        alan(2, 2, "Güvenlik", self.mail_guvenlik)
        self.mail_alicilar = QLineEdit()
        self.mail_alicilar.setPlaceholderText("ali@firma.com.tr, destek@firma.com.tr")
        self.mail_ne_zaman = QComboBox()
        self.mail_ne_zaman.addItem("Her otomatik yedekten sonra", "her")
        self.mail_ne_zaman.addItem("Yalnızca sorun olunca", "sorun")
        alan(4, 0, "Alıcılar (virgülle ayırın)", self.mail_alicilar, 2)
        alan(4, 2, "Ne zaman gönderilsin", self.mail_ne_zaman)
        for sutun, oran in ((0, 3), (1, 3), (2, 2)):
            izgara.setColumnStretch(sutun, oran)
        md.addLayout(izgara)

        self.mail_ek_zip = QCheckBox("Yedek zip dosyalarını ekle")
        self.mail_ek_zip.setToolTip("Zip içindeki Excel/PDF raporlarda cihaz kullanıcı adı ve "
                                    "şifresi yazar.")
        md.addWidget(self.mail_ek_zip)
        self.mail_ipucu = QLabel()
        self.mail_ipucu.setObjectName("soluk")
        self.mail_ipucu.setWordWrap(True)
        md.addWidget(self.mail_ipucu)

        mb = QHBoxLayout()
        self.mail_kuyruk = QLabel("")
        self.mail_kuyruk.setStyleSheet("color:%s;" % tema.SARI)
        self.mail_kuyruk_btn = ortak.buton("Bekleyenleri Gönder", "mail")
        self.mail_kuyruk_btn.clicked.connect(self._mail_kuyruk)
        self.mail_test_btn = ortak.buton("Test Maili Gönder", "mail")
        self.mail_test_btn.clicked.connect(self._mail_test)
        mail_kaydet = ortak.buton("Kaydet", None, "birincil")
        mail_kaydet.clicked.connect(self._mail_kaydet)
        mb.addWidget(self.mail_kuyruk)
        mb.addWidget(self.mail_kuyruk_btn)
        mb.addStretch(1)
        mb.addWidget(self.mail_test_btn)
        mb.addWidget(mail_kaydet)
        md.addLayout(mb)

        self.mail_hazir.currentTextChanged.connect(lambda _m: self._mail_hazir_uygula())
        self.mail_kadi.editingFinished.connect(self._mail_adres_degisti)
        self.mail_acik.toggled.connect(self._mail_alanlari)
        return kart

    def _mail_hazir_uygula(self):
        sunucu, port, guv = mail_gonder.hazir_sunucu(self.mail_hazir.currentText(),
                                                      self.mail_kadi.text().strip())
        elle = self.mail_hazir.currentText() == "Elle gir"
        if not elle:
            if sunucu:
                self.mail_sunucu.setText(sunucu)
            self.mail_port.setValue(port)
            self.mail_guvenlik.setCurrentIndex(max(0, self.mail_guvenlik.findData(guv)))
        ipucu = {
            "Gmail / Google Workspace": "Gmail: normal şifre çalışmaz. Google Hesabı > Güvenlik > "
            "2 Adımlı Doğrulama'yı açın, sonra 'Uygulama şifreleri'nden 16 haneli şifre alıp "
            "buraya yazın.",
            "Office 365 / Outlook": "Office 365: hesapta 'SMTP AUTH' açık olmalı; çok faktörlü "
            "doğrulama varsa uygulama şifresi gerekir.",
            "Firma maili (hosting / cPanel)": "Firma maili: sunucu genelde mail.alanadiniz "
            "olur (465 SSL). Farklıysa hosting firmanızın verdiği SMTP bilgisini yazın.",
        }.get(self.mail_hazir.currentText(), "")
        self.mail_ipucu.setText(ipucu)
        self.mail_ipucu.setVisible(bool(ipucu))

    def _mail_adres_degisti(self):
        if self.mail_hazir.currentText().startswith("Firma maili"):
            self._mail_hazir_uygula()

    def _mail_alanlari(self, acik):
        for w in (self.mail_hazir, self.mail_kadi, self.mail_sifre, self.mail_sunucu,
                  self.mail_port, self.mail_guvenlik, self.mail_alicilar, self.mail_ne_zaman,
                  self.mail_ek_zip, self.mail_test_btn):
            w.setEnabled(acik)

    def _mail_formu(self):
        kadi = self.mail_kadi.text().strip()
        return {"acik": self.mail_acik.isChecked(), "hazir": self.mail_hazir.currentText(),
                "sunucu": self.mail_sunucu.text().strip(), "port": self.mail_port.value(),
                "guvenlik": self.mail_guvenlik.currentData(), "kullanici": kadi,
                "sifre": self.mail_sifre.text(),
                "gonderen_adi": mail_gonder.ayar().get("gonderen_adi"),
                "alicilar": self.mail_alicilar.text().strip() or kadi,
                "ne_zaman": self.mail_ne_zaman.currentData(), "ek_pdf": False,
                "ek_zip": self.mail_ek_zip.isChecked()}

    def _mail_yukle(self):
        a = mail_gonder.ayar()
        self.mail_acik.blockSignals(True)
        self.mail_acik.setChecked(bool(a["acik"]))
        self.mail_acik.blockSignals(False)
        self.mail_hazir.blockSignals(True)
        i = self.mail_hazir.findText(a.get("hazir", ""))
        self.mail_hazir.setCurrentIndex(i if i >= 0 else 0)
        self.mail_hazir.blockSignals(False)
        self.mail_kadi.setText(a.get("kullanici", ""))
        self.mail_sifre.setText(a.get("sifre", ""))
        self.mail_alicilar.setText(a.get("alicilar", ""))
        self.mail_ne_zaman.setCurrentIndex(max(0, self.mail_ne_zaman.findData(a.get("ne_zaman"))))
        self.mail_ek_zip.setChecked(bool(a.get("ek_zip")))
        if a.get("sunucu"):
            self.mail_sunucu.setText(a["sunucu"])
            self.mail_port.setValue(int(a.get("port") or 465))
            self.mail_guvenlik.setCurrentIndex(max(0, self.mail_guvenlik.findData(a.get("guvenlik"))))
            self.mail_ipucu.hide()
        else:
            self._mail_hazir_uygula()
        self._mail_alanlari(bool(a["acik"]))
        self._mail_kuyruk_goster()

    def _mail_kuyruk_goster(self):
        n = mail_gonder.kuyruk_sayisi()
        self.mail_kuyruk.setText("%d mail gönderilmeyi bekliyor" % n if n else "")
        self.mail_kuyruk.setVisible(bool(n))
        self.mail_kuyruk_btn.setVisible(bool(n))

    def _mail_dogrula(self, a):
        if not a["kullanici"] or "@" not in a["kullanici"]:
            return "Gönderen mail adresini girin."
        if not a["sifre"]:
            return "Mail şifresini girin."
        if not a["sunucu"]:
            return "SMTP sunucusunu girin."
        if not all("@" in x for x in mail_gonder.alici_listesi(a["alicilar"])):
            return "Alıcı adreslerini kontrol edin."
        return None

    def _mail_kaydet(self):
        a = self._mail_formu()
        if a["acik"]:
            hata = self._mail_dogrula(a)
            if hata:
                ortak.uyari(self, "Mail ayarları", hata)
                return
        mail_gonder.kaydet(a)
        self.mail_alicilar.setText(a["alicilar"])
        ortak.bilgi(self, "Mail ayarları", "Kaydedildi. %s" % (
            "Otomatik yedek sonuçları %s adresine gönderilecek." % a["alicilar"] if a["acik"]
            else "Mail bildirimi kapalı."))

    def _mail_test(self):
        a = self._mail_formu()
        hata = self._mail_dogrula(a)
        if hata:
            ortak.uyari(self, "Mail ayarları", hata)
            return
        self.mail_test_btn.setEnabled(False)
        self.mail_test_btn.setText("Gönderiliyor...")
        isci = isciler.FonksiyonIscisi(mail_gonder.test_gonder, a)

        def sifirla():
            self.mail_test_btn.setEnabled(True)
            self.mail_test_btn.setText("Test Maili Gönder")
        isci.bitti.connect(lambda _s: (sifirla(), ortak.bilgi(
            self, "Test maili", "Test maili gönderildi: %s\n\nGelen kutusunu (ve gereksiz/spam "
            "klasörünü) kontrol edin. Ayarları kalıcı yapmak için 'Kaydet'e basın." % a["alicilar"])))
        isci.hata.connect(lambda h: (sifirla(), ortak.uyari(
            self, "Test maili gönderilemedi",
            (h.split(": ", 1)[1] if h.startswith("MailHatasi") and ": " in h else h)
            or "Bilinmeyen hata")))
        isciler.baslat(self, isci)

    def _mail_kuyruk(self):
        self.mail_kuyruk_btn.setEnabled(False)
        isci = isciler.FonksiyonIscisi(mail_gonder.kuyrugu_gonder)

        def bitti(sonuc):
            self.mail_kuyruk_btn.setEnabled(True)
            gonderilen, kalan = sonuc
            self._mail_kuyruk_goster()
            (ortak.bilgi if not kalan else ortak.uyari)(
                self, "Bekleyen mailler", "%d mail gönderildi%s." % (
                    gonderilen, (", %d mail hâlâ gönderilemiyor (hata kaydına bakın)" % kalan)
                    if kalan else ""))
        isci.bitti.connect(bitti)
        isci.hata.connect(lambda h: (self.mail_kuyruk_btn.setEnabled(True),
                                     ortak.uyari(self, "Hata", h)))
        isciler.baslat(self, isci)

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
