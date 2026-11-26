"""Aylık otomatik yedek: cihaz listesi, gün/saat, Windows zamanlanmış görevi."""

import sys

from PySide6.QtCore import QTime
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QGridLayout, QHBoxLayout,
                               QHeaderView, QLabel, QLineEdit, QScrollArea, QSpinBox, QTableWidget,
                               QTableWidgetItem, QTimeEdit, QVBoxLayout, QWidget)

from .. import yedekleme, yollar, zamanlayici
from . import isciler, ortak, tema


class OtomatikSayfasi(QWidget):
    def __init__(self):
        super().__init__()
        sayfa, d = ortak.sayfa_iskeleti(
            "Aylık Otomatik Yedek",
            "Seçtiğiniz cihazlar her ay belirlediğiniz gün ve saatte, bilgisayarda oturum açık "
            "olmasa bile otomatik yedeklenir; yedekler Yedek Geçmişi'nde görünür. PC o gün kapalıysa "
            "ilk açılışta yapılır.")
        dis = QVBoxLayout(self)
        dis.setContentsMargins(0, 0, 0, 0)
        kaydirma = QScrollArea()
        kaydirma.setWidgetResizable(True)
        kaydirma.setWidget(sayfa)
        dis.addWidget(kaydirma)

        self.yonetici_banner = ortak.Banner(
            "Zamanlanmış görevi kurmak / kaldırmak için yönetici yetkisi gerekir. Ayarları yine "
            "de kaydedebilirsiniz.", "uyari", "Yönetici Olarak Yeniden Aç")
        self.yonetici_banner.buton.clicked.connect(self._yonetici)
        d.addWidget(self.yonetici_banner)
        self.exe_banner = ortak.Banner("Geliştirme modunda çalışıyor (.py) — zamanlanmış görev "
                                       "yalnızca derlenmiş .exe sürümünde kurulabilir.", "uyari")
        d.addWidget(self.exe_banner)

        # durum kartı
        durum_kart, dd = ortak.kart("Durum")
        satir = QHBoxLayout()
        self.gorev_rozet = ortak.rozet("…", tema.METIN_SOLUK, tema.KENARLIK)
        self.gorev_metin = QLabel("")
        self.gorev_metin.setObjectName("soluk")
        satir.addWidget(QLabel("Zamanlanmış görev:"))
        satir.addWidget(self.gorev_rozet)
        satir.addSpacing(10)
        satir.addWidget(self.gorev_metin, 1)
        dd.addLayout(satir)
        d.addWidget(durum_kart)

        # zaman kartı
        zaman_kart, zd = ortak.kart("Zamanlama")
        izgara = QGridLayout()
        izgara.setHorizontalSpacing(14)
        self.firma = QLineEdit()
        self.firma.setPlaceholderText("Yedekler bu ada göre klasörlenir")
        self.gun = QSpinBox()
        self.gun.setRange(1, 28)
        self.gun.setSuffix(". gün")
        self.gun.setToolTip("29-31 bazı aylarda olmadığı için 1-28 arası seçilebilir")
        self.saat = QTimeEdit()
        self.saat.setDisplayFormat("HH:mm")
        for sutun, (e, w) in enumerate([("Firma / Lokasyon", self.firma),
                                        ("Ayın günü", self.gun), ("Saat", self.saat)]):
            l = QLabel(e)
            l.setObjectName("soluk")
            izgara.addWidget(l, 0, sutun)
            izgara.addWidget(w, 1, sutun)
        izgara.setColumnStretch(0, 3)
        izgara.setColumnStretch(1, 1)
        izgara.setColumnStretch(2, 1)
        zd.addLayout(izgara)
        d.addWidget(zaman_kart)

        # cihaz kartı
        cihaz_kart, cd = ortak.kart(
            "Otomatik yedeklenecek cihazlar",
            "Cihaz eklemek için Cihazlar sayfasından yedek alın ve 'Aylık Otomatik Yedeğe Ekle'ye "
            "basın. Şifreler bu bilgisayara özel şifrelenerek (Windows DPAPI) saklanır.")
        self.tablo = QTableWidget(0, 4)
        self.tablo.setHorizontalHeaderLabels(["Marka", "IP Adresi", "Cihaz", "Kullanıcı"])
        self.tablo.verticalHeader().hide()
        self.tablo.setShowGrid(False)
        self.tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tablo.verticalHeader().setDefaultSectionSize(32)
        self.tablo.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tablo.setMinimumHeight(150)
        cd.addWidget(self.tablo, 1)
        sil = ortak.buton("Seçili Cihazı Çıkar", "sil", "tehlike")
        sil.clicked.connect(self._cihaz_sil)
        sat = QHBoxLayout()
        sat.addWidget(sil)
        sat.addStretch(1)
        cd.addLayout(sat)
        d.addWidget(cihaz_kart, 1)

        alt = QHBoxLayout()
        self.kaldir_btn = ortak.buton("Görevi Kaldır", "sil", "tehlike")
        self.test_btn = ortak.buton("Şimdi Test Et", "yenile",
                                    ipucu="Kayıtlı cihazları şimdi yedekler")
        self.kaydet_btn = ortak.buton("Kaydet ve Görevi Kur", "otomatik", "birincil")
        alt.addWidget(self.kaldir_btn)
        alt.addStretch(1)
        alt.addWidget(self.test_btn)
        alt.addWidget(self.kaydet_btn)
        d.addLayout(alt)
        self.kaydet_btn.clicked.connect(self._kaydet)
        self.kaldir_btn.clicked.connect(self._kaldir)
        self.test_btn.clicked.connect(self._test)

    # ------------------------------------------------------------------
    def yenile(self):
        oto = yedekleme.otomatik_ayar()
        self.firma.setText(oto.get("firma", ""))
        self.gun.setValue(int(oto.get("gun", 1)))
        sa, dk = (oto.get("saat") or "09:00").split(":")
        self.saat.setTime(QTime(int(sa), int(dk)))
        cihazlar = oto.get("cihazlar", [])
        self.tablo.setRowCount(len(cihazlar))
        for i, c in enumerate(cihazlar):
            for s, v in enumerate([c["marka"], c["ip"], c.get("ad") or c.get("model") or "",
                                   c.get("kullanici", "")]):
                self.tablo.setItem(i, s, QTableWidgetItem(v))
        windows = sys.platform == "win32"
        derlenmis = yedekleme.gorev_hedefi() is not None
        yonetici = zamanlayici.yonetici_mi()
        self.yonetici_banner.setVisible(windows and derlenmis and not yonetici)
        self.exe_banner.setVisible(not derlenmis)
        self.kaldir_btn.setEnabled(windows and yonetici)
        self.test_btn.setEnabled(bool(cihazlar))
        self.kaydet_btn.setText("Kaydet ve Görevi Kur" if derlenmis and windows else "Kaydet")
        self._gorev_durumu()

    def _gorev_durumu(self):
        if sys.platform != "win32":
            self._rozet("Windows değil", tema.METIN_SOLUK, tema.KENARLIK)
            self.gorev_metin.setText("Zamanlanmış görev yalnızca Windows'ta kullanılabilir.")
            return
        var, cikti = zamanlayici.durum()
        oto = yedekleme.otomatik_ayar()
        if var:
            self._rozet("KURULU", tema.YESIL, tema.YESIL_ACIK)
            sonraki = ""
            for satir in cikti.splitlines():
                if ":" in satir and satir.split(":")[0].strip().lower() in (
                        "next run time", "sonraki çalışma zamanı"):
                    sonraki = satir.split(":", 1)[1].strip()
            self.gorev_metin.setText("Her ayın %s. günü %s  •  %d cihaz%s" % (
                oto.get("gun", "?"), oto.get("saat", "?"), len(oto.get("cihazlar", [])),
                ("  •  sonraki: " + sonraki) if sonraki else ""))
        else:
            self._rozet("KURULU DEĞİL", tema.SARI, tema.SARI_ACIK)
            self.gorev_metin.setText("Otomatik yedek şu an çalışmayacak.")

    def _rozet(self, metin, renk, zemin):
        self.gorev_rozet.setText(metin)
        self.gorev_rozet.setStyleSheet(
            "background:%s;color:%s;border-radius:9px;padding:2px 9px;font-weight:700;"
            "font-size:9pt;" % (zemin, renk))

    def _ipler(self):
        return [self.tablo.item(i, 1).text() for i in range(self.tablo.rowCount())]

    def _cihaz_sil(self):
        for idx in sorted((r.row() for r in self.tablo.selectionModel().selectedRows()), reverse=True):
            self.tablo.removeRow(idx)

    def _zaman_kaydet(self):
        yedekleme.otomatik_zaman_kaydet(self.firma.text().strip(), self.gun.value(),
                                        self.saat.time().toString("HH:mm"), self._ipler())

    def _kaydet(self):
        self._zaman_kaydet()
        hedef = yedekleme.gorev_hedefi()
        if not self._ipler():
            ortak.bilgi(self, "Kaydedildi", "Ayarlar kaydedildi. Listede cihaz olmadığı için "
                                            "görev kurulmadı.")
        elif sys.platform != "win32" or not hedef:
            ortak.bilgi(self, "Kaydedildi", "Ayarlar kaydedildi. (Görev yalnızca Windows'ta "
                                            "derlenmiş exe ile kurulabilir.)")
        elif not zamanlayici.yonetici_mi():
            if ortak.soru(self, "Yönetici yetkisi gerekiyor",
                          "Ayarlar kaydedildi.\n\nGörevi kurmak için program yönetici olarak "
                          "yeniden açılmalı. Şimdi yeniden açılsın mı?"):
                self._yonetici()
        else:
            basari, mesaj = zamanlayici.kur(hedef, self.gun.value(),
                                            self.saat.time().toString("HH:mm"),
                                            yollar.veri_klasoru())
            if basari:
                ortak.bilgi(self, "Görev kuruldu", "Her ayın %d. günü saat %s otomatik yedek "
                            "alınacak." % (self.gun.value(), self.saat.time().toString("HH:mm")))
            else:
                ortak.uyari(self, "Görev kurulamadı", mesaj)
        self.yenile()

    def _kaldir(self):
        if not ortak.soru(self, "Görevi kaldır", "Aylık otomatik yedek görevi kaldırılsın mı?\n"
                                                 "(Cihaz listesi ve ayarlar silinmez.)"):
            return
        basari, mesaj = zamanlayici.kaldir()
        (ortak.bilgi if basari else ortak.uyari)(self, "Görev", "Görev kaldırıldı." if basari else mesaj)
        self.yenile()

    def _test(self):
        self._zaman_kaydet()
        if not ortak.soru(self, "Test çalıştırması", "Kayıtlı %d cihaz şimdi yedeklenecek. "
                          "Devam edilsin mi?" % len(self._ipler())):
            return
        self.test_btn.setEnabled(False)
        self.test_btn.setText("Çalışıyor...")
        isci = isciler.FonksiyonIscisi(yedekleme.otomatik_calis)
        isci.bitti.connect(self._test_bitti)
        isci.hata.connect(lambda h: (self._test_bitti([]), ortak.uyari(self, "Hata", h)))
        isciler.baslat(self, isci)

    def _test_bitti(self, sonuclar):
        self.test_btn.setEnabled(True)
        self.test_btn.setText("Şimdi Test Et")
        if sonuclar:
            basarili = sum(1 for s in sonuclar if s["basari"])
            satirlar = ["%s  %s  %s" % ("[TAMAM]" if s["basari"] else "[HATA]", s["ip"],
                                      "" if s["basari"] else s["hata"]) for s in sonuclar]
            ortak.bilgi(self, "Test bitti", "%d/%d cihaz başarılı.\n\n%s" % (basarili, len(sonuclar), "\n".join(satirlar)))

    def _yonetici(self):
        if zamanlayici.yonetici_olarak_yeniden_baslat("--sayfa otomatik"):
            QApplication.quit()
        else:
            ortak.uyari(self, "Açılamadı", "Program yönetici olarak açılamadı (UAC onayı "
                                           "verilmedi olabilir).")
