"""Yedekleme ilerlemesi ve sonuçları."""

import datetime as dt
import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QPlainTextEdit,
                               QProgressBar, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from .. import yedekleme, yollar
from . import isciler, ortak, tema

SUTUNLAR = ["", "IP Adresi", "Marka", "Model / Ad", "Durum", "Kamera", "Disk", ""]


class IslemSayfasi(QWidget):
    bitti = Signal()
    otomatige_ekle_istendi = Signal(str, list)

    def __init__(self):
        super().__init__()
        self.secimler, self.sonuclar, self.firma = [], {}, ""
        self.isci = None
        sayfa, d = ortak.sayfa_iskeleti("Yedekleme", "Seçilen cihazların yedeklenme durumu.")
        dis = QVBoxLayout(self)
        dis.setContentsMargins(0, 0, 0, 0)
        dis.addWidget(sayfa)

        ozet_kart, od = ortak.kart()
        ust = QHBoxLayout()
        self.baslik = QLabel("Henüz yedekleme başlatılmadı")
        self.baslik.setObjectName("kartBaslik")
        self.sayac = QLabel("")
        self.sayac.setObjectName("soluk")
        ust.addWidget(self.baslik, 1)
        ust.addWidget(self.sayac)
        od.addLayout(ust)
        self.cubuk = QProgressBar()
        self.cubuk.setRange(0, 100)
        self.cubuk.setValue(0)
        od.addWidget(self.cubuk)
        self.alt_durum = QLabel("Cihazlar sayfasından cihaz seçip 'Seçilenleri Yedekle'ye basın.")
        self.alt_durum.setObjectName("soluk")
        od.addWidget(self.alt_durum)
        d.addWidget(ozet_kart)

        bolucu = QSplitter(Qt.Vertical)
        self.tablo = QTableWidget(0, len(SUTUNLAR))
        self.tablo.setHorizontalHeaderLabels(SUTUNLAR)
        self.tablo.verticalHeader().hide()
        self.tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tablo.setShowGrid(False)
        self.tablo.verticalHeader().setDefaultSectionSize(44)
        bas = self.tablo.horizontalHeader()
        bas.setHighlightSections(False)
        for s, g in [(0, 34), (1, 120), (2, 90), (5, 104), (6, 50), (7, 150)]:
            bas.setSectionResizeMode(s, QHeaderView.Fixed)
            self.tablo.setColumnWidth(s, g)
        self._esnek = ortak.EsnekSutunlar(self.tablo, {3: 190, 4: 170})
        self.tablo.cellDoubleClicked.connect(self._cift_tik)
        bolucu.addWidget(self.tablo)
        self.log = QPlainTextEdit()
        self.log.setObjectName("log")
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(3000)
        bolucu.addWidget(self.log)
        bolucu.setSizes([380, 160])
        d.addWidget(bolucu, 1)

        alt = QHBoxLayout()
        self.iptal_btn = ortak.buton("Durdur", "hata", "tehlike",
                                     "Sıradaki cihazlara geçmeden durdurur (çalışan cihaz bitirilir)")
        self.klasor_btn = ortak.buton("Yedek Klasörünü Aç", "klasor")
        self.mail_btn = ortak.buton("Maille Gönder", "mail",
                                    ipucu="Sonuç özetini ve yedek zip dosyalarını Ayarlar'daki "
                                          "alıcılara gönderir")
        self.oto_btn = ortak.buton("Aylık Otomatik Yedeğe Ekle", "otomatik", "birincil")
        alt.addWidget(self.iptal_btn)
        alt.addStretch(1)
        alt.addWidget(self.klasor_btn)
        alt.addWidget(self.mail_btn)
        alt.addWidget(self.oto_btn)
        d.addLayout(alt)
        self.iptal_btn.clicked.connect(self._iptal)
        self.klasor_btn.clicked.connect(self._klasor_ac)
        self.mail_btn.clicked.connect(self._maille_gonder)
        self.oto_btn.clicked.connect(self._otomatige_ekle)
        self._butonlar(calisiyor=False, sonuc_var=False)

    # ------------------------------------------------------------------
    def _butonlar(self, calisiyor, sonuc_var):
        self.iptal_btn.setVisible(calisiyor)
        for b in (self.klasor_btn, self.mail_btn, self.oto_btn):
            b.setVisible(sonuc_var and not calisiyor)

    def _log(self, metin):
        self.log.appendPlainText("[%s] %s" % (dt.datetime.now().strftime("%H:%M:%S"), metin))

    def _hucre(self, metin, renk=None, kalin=False):
        h = QTableWidgetItem("" if metin is None else str(metin))
        if renk:
            h.setForeground(QColor(renk))
        if kalin:
            f = h.font(); f.setBold(True); h.setFont(f)
        return h

    def calisiyor_mu(self):
        return self.isci is not None

    def baslat(self, firma, secimler, hatirla=True):
        self.firma, self.secimler, self.sonuclar = firma, secimler, {}
        self.hatirla = hatirla
        self.tablo.setRowCount(0)
        self.log.clear()
        for i, (c, kadi, _s) in enumerate(secimler):
            self.tablo.insertRow(i)
            ikon = QTableWidgetItem()
            ikon.setIcon(tema.simge("bekle", "#94A3B8", 16))
            self.tablo.setItem(i, 0, ikon)
            self.tablo.setItem(i, 1, self._hucre(c.ip, kalin=True))
            self.tablo.setItem(i, 2, self._hucre(c.marka, tema.DAHUA_RENK if c.marka == "Dahua"
                                                 else tema.HIK_RENK, True))
            self.tablo.setItem(i, 3, self._hucre(" — ".join(x for x in (c.model, c.ad) if x) or "—"))
            self.tablo.setItem(i, 4, self._hucre("Sırada", tema.METIN_SOLUK))
            cub = QProgressBar()
            cub.setRange(0, 100)
            cub.setValue(0)
            cub.setFixedHeight(8)
            kap = QWidget()
            kd = QVBoxLayout(kap)
            kd.setContentsMargins(8, 0, 10, 0)
            kd.addWidget(cub)
            self.tablo.setCellWidget(i, 7, kap)
        self.baslik.setText("Yedekleniyor%s" % ("  •  " + firma if firma else ""))
        self._sayac_guncelle()
        self.cubuk.setValue(0)
        self._log("%d cihaz için yedekleme başladı (veri klasörü: %s)"
                  % (len(secimler), yollar.veri_klasoru()))
        self._butonlar(calisiyor=True, sonuc_var=False)
        self.isci = isciler.YedeklemeIscisi(firma, secimler, yedekleme.kamera_sifreleri_yukle())
        self.isci.cihaz_basladi.connect(self._cihaz_basladi)
        self.isci.cihaz_ilerleme.connect(self._cihaz_ilerleme)
        self.isci.cihaz_bitti.connect(self._cihaz_bitti)
        self.isci.bitti.connect(self._hepsi_bitti)
        self.isci.hata.connect(lambda h: (self._log("HATA: " + h), self._hepsi_bitti([])))
        isciler.baslat(self, self.isci)

    def _cubuk(self, i):
        kap = self.tablo.cellWidget(i, 7)
        return kap.findChild(QProgressBar) if kap else None

    def _sayac_guncelle(self):
        n = len(self.secimler)
        biten = len(self.sonuclar)
        basarili = sum(1 for s in self.sonuclar.values() if s["basari"])
        self.sayac.setText("%d / %d tamamlandı  •  %d başarılı  •  %d hatalı"
                           % (biten, n, basarili, biten - basarili))

    def _cihaz_basladi(self, i):
        c = self.secimler[i][0]
        self.tablo.setItem(i, 0, QTableWidgetItem(tema.simge("yenile", tema.VURGU, 16), ""))
        self.tablo.setItem(i, 4, self._hucre("Başlıyor...", tema.VURGU))
        self.alt_durum.setText("%s (%s) yedekleniyor..." % (c.ip, c.marka))
        self._log("%s — %s yedekleniyor" % (c.ip, c.marka))

    def _cihaz_ilerleme(self, i, mesaj, yuzde):
        self.tablo.item(i, 4).setText(mesaj)
        cub = self._cubuk(i)
        if cub and yuzde >= 0:
            cub.setValue(yuzde)
            toplam = (len(self.sonuclar) * 100 + yuzde) / max(len(self.secimler), 1)
            self.cubuk.setValue(int(toplam))
        self._log("%s — %s" % (self.secimler[i][0].ip, mesaj))

    def _cihaz_bitti(self, i, sonuc):
        self.sonuclar[i] = sonuc
        cub = self._cubuk(i)
        if sonuc["basari"]:
            o = sonuc["ozet"]
            self.tablo.setItem(i, 0, QTableWidgetItem(tema.simge("tamam", tema.YESIL, 16), ""))
            metin = "Tamamlandı" + ("  (eksik: %d bölüm)" % len(sonuc["eksik"]) if sonuc["eksik"] else "")
            self.tablo.setItem(i, 4, self._hucre(metin, tema.SARI if sonuc["eksik"] else tema.YESIL, True))
            self.tablo.item(i, 4).setToolTip("\n".join(sonuc["eksik"]) or sonuc["klasor"])
            bagli = " (%d bağlı)" % o.get("bagli", 0) if o.get("kamera") else ""
            self.tablo.setItem(i, 5, self._hucre("%d%s" % (o.get("kamera", 0), bagli)))
            self.tablo.setItem(i, 6, self._hucre(o.get("disk", 0)))
            if o.get("model"):
                ad = sonuc.get("ad") or ""
                self.tablo.item(i, 3).setText(o["model"] + ("  —  " + ad if ad and ad != o["model"] else ""))
            if cub:
                cub.setValue(100)
            kap = QWidget()
            kd = QHBoxLayout(kap)
            kd.setContentsMargins(4, 0, 4, 0)
            kd.setSpacing(4)
            dugmeler = [("excel", "Excel raporunu aç", sonuc["rapor"])]
            if sonuc.get("pdf"):
                dugmeler.append(("islem", "PDF raporunu aç", sonuc["pdf"]))
            dugmeler.append(("klasor", "Yedek klasörünü aç", sonuc["klasor"]))
            for ad, ipucu, yol in dugmeler:
                b = ortak.buton("", ad, ipucu=ipucu)
                b.setFixedSize(32, 30)
                b.setStyleSheet("padding:0; min-height:0;")
                b.clicked.connect(lambda _=False, y=yol: ortak.dosya_ac(y))
                kd.addWidget(b)
            kd.addStretch(1)
            self.tablo.setCellWidget(i, 7, kap)
            # Sağlık durumunu durum hücresinin ipucuna ekle
            uyarilar = sonuc.get("uyarilar", [])
            onemli = [m for o, m in uyarilar if o in ("hata", "uyari")]
            if onemli:
                mevcut = self.tablo.item(i, 4).toolTip()
                self.tablo.item(i, 4).setToolTip((mevcut + "\n\n" if mevcut else "")
                                                 + "Sağlık:\n• " + "\n• ".join(onemli))
            self._log("%s — TAMAM: %d kamera, %d disk  |  klasör: %s"
                      % (sonuc["ip"], o.get("kamera", 0), o.get("disk", 0), sonuc["klasor"]))
            for e in sonuc["eksik"]:
                self._log("%s — ! %s" % (sonuc["ip"], e))
            for o2, m in uyarilar:
                if o2 in ("hata", "uyari"):
                    self._log("%s — SAĞLIK (%s): %s" % (sonuc["ip"], o2.upper(), m))
            if getattr(self, "hatirla", False):
                cihaz, kadi, sifre = self.secimler[i]
                yedekleme.cihaz_kimligi_kaydet(cihaz, kadi, sifre)
        else:
            self.tablo.setItem(i, 0, QTableWidgetItem(tema.simge("hata", tema.KIRMIZI, 16), ""))
            self.tablo.setItem(i, 4, self._hucre(sonuc["hata"], tema.KIRMIZI, True))
            self.tablo.item(i, 4).setToolTip(sonuc["hata"])
            self.tablo.removeCellWidget(i, 7)
            self._log("%s — HATA: %s" % (sonuc["ip"], sonuc["hata"]))
        self._sayac_guncelle()
        self.cubuk.setValue(int(len(self.sonuclar) * 100 / max(len(self.secimler), 1)))

    def _hepsi_bitti(self, _sonuclar):
        self.isci = None
        n = len(self.secimler)
        basarili = sum(1 for s in self.sonuclar.values() if s["basari"])
        if basarili == n and n:
            self.baslik.setText("Yedekleme tamamlandı — tüm cihazlar başarılı")
        elif basarili:
            self.baslik.setText("Yedekleme tamamlandı — %d/%d cihaz başarılı" % (basarili, n))
        else:
            self.baslik.setText("Yedekleme başarısız")
        self.alt_durum.setText("Yedekler: %s" % yollar.yedek_kok())
        self.cubuk.setValue(100)
        self._log("Bitti: %d/%d başarılı" % (basarili, n))
        self._butonlar(calisiyor=False, sonuc_var=bool(self.sonuclar))
        self.oto_btn.setEnabled(basarili > 0)
        self.bitti.emit()

    def _cift_tik(self, satir, _sutun):
        s = self.sonuclar.get(satir)
        if s and s["basari"]:
            ortak.dosya_ac(s["rapor"])

    def _iptal(self):
        if self.isci:
            self.isci.iptal.set()
            self.iptal_btn.setEnabled(False)
            self._log("Durduruluyor — çalışan cihaz bitince duracak...")

    def _klasor_ac(self):
        basarili = [s for s in self.sonuclar.values() if s["basari"]]
        if len(basarili) == 1:
            ortak.dosya_ac(basarili[0]["klasor"])
        else:
            kok = yollar.yedek_kok()
            ortak.dosya_ac(os.path.join(kok, self.firma) if self.firma and
                           os.path.isdir(os.path.join(kok, self.firma)) else kok)

    def _maille_gonder(self):
        from .. import mail_gonder
        sonuclar = [self.sonuclar[i] for i in sorted(self.sonuclar)]
        self.mail_btn.setEnabled(False)
        self.mail_btn.setText("Gönderiliyor...")
        self._log("Mail gönderiliyor...")
        isci = isciler.FonksiyonIscisi(mail_gonder.elle_gonder, self.firma, sonuclar)

        def bitti(alicilar):
            self._mail_btn_sifirla()
            self._log("Mail gönderildi: %s" % alicilar)
            ortak.bilgi(self, "Mail gönderildi", "Yedek sonucu ve zip dosyaları gönderildi:\n%s"
                        % alicilar)

        def hata(h):
            self._mail_btn_sifirla()
            metin = h.split(": ", 1)[1] if h.startswith("MailHatasi: ") else h
            self._log("Mail gönderilemedi: %s" % metin)
            ortak.uyari(self, "Mail gönderilemedi", metin)
        isci.bitti.connect(bitti)
        isci.hata.connect(hata)
        isciler.baslat(self, isci)

    def _mail_btn_sifirla(self):
        self.mail_btn.setEnabled(True)
        self.mail_btn.setText("Maille Gönder")

    def _otomatige_ekle(self):
        secimler = [self.secimler[i] for i, s in self.sonuclar.items() if s["basari"]]
        self.otomatige_ekle_istendi.emit(self.firma, secimler)
