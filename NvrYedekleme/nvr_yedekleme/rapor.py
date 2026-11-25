"""Tek sayfalık, bölümlü Excel yedek raporu."""

import datetime as dt

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

RENK_BASLIK = "1F3864"
RENK_BOLUM = "2E5C8A"
RENK_TABLO = "D9E2F3"
KENAR = Border(*[Side(style="thin", color="B4C6E7")] * 4)


class RaporSayfasi:
    """Tek bir Excel sayfasına üst üste bölümler yazar."""

    def __init__(self, ws, span=9):
        self.ws = ws
        self.satir = 1
        self.span = max(span, 2)
        self.genislikler = {}

    def _genislik_kaydet(self, sutun, deger):
        uzunluk = len(str(deger)) + 3
        if uzunluk > self.genislikler.get(sutun, 0):
            self.genislikler[sutun] = uzunluk

    def _birlestir(self, satir, c1, c2):
        if c2 > c1:
            self.ws.merge_cells(start_row=satir, start_column=c1, end_row=satir, end_column=c2)

    def ana_baslik(self, metin, alt_metin="", giris=None):
        kutu_var = bool(giris) and self.span >= 6
        baslik_bitis = self.span - 3 if kutu_var else self.span
        h = self.ws.cell(row=self.satir, column=1, value=metin)
        h.font = Font(bold=True, size=14, color="FFFFFF")
        h.fill = PatternFill("solid", fgColor=RENK_BASLIK)
        h.alignment = Alignment(vertical="center")
        self._birlestir(self.satir, 1, baslik_bitis)
        self.ws.row_dimensions[self.satir].height = 24
        if kutu_var:
            self._giris_kutusu(giris, self.satir, self.span - 2, self.span)
        self.satir += 1
        if alt_metin:
            a = self.ws.cell(row=self.satir, column=1, value=alt_metin)
            a.font = Font(italic=True, size=10, color="404040")
            self._birlestir(self.satir, 1, baslik_bitis)
            self.satir += 1
        self.satir += 1
        if giris and not kutu_var:
            self.bolum("KAYIT CİHAZI GİRİŞ BİLGİLERİ")
            self.alanlar([("Kullanıcı Adı", giris.get("kullanici", "")),
                          ("Şifre", giris.get("sifre", ""))])
            self.bosluk()

    def _giris_kutusu(self, giris, r, c1, c2):
        vurgu = PatternFill("solid", fgColor="C9A400")

        def yaz(satir, etiket, deger, baslik=False):
            e = self.ws.cell(row=satir, column=c1, value=etiket)
            e.fill = vurgu
            e.font = Font(bold=True, size=11 if baslik else 10, color="000000")
            e.alignment = Alignment(horizontal="center" if baslik else "left", vertical="center")
            if baslik:
                self._birlestir(satir, c1, c2)
            else:
                d = self.ws.cell(row=satir, column=c1 + 1, value=deger)
                d.font = Font(bold=True, color="000000")
                d.alignment = Alignment(vertical="center")
                self._birlestir(satir, c1 + 1, c2)
            for sutun in range(c1, c2 + 1):
                self.ws.cell(row=satir, column=sutun).border = KENAR

        yaz(r, "🔑 KAYIT CİHAZI GİRİŞİ", None, baslik=True)
        yaz(r + 1, "Kullanıcı", giris.get("kullanici", ""))
        yaz(r + 2, "Şifre", giris.get("sifre", ""))

    def bolum(self, metin):
        h = self.ws.cell(row=self.satir, column=1, value=metin)
        h.font = Font(bold=True, size=12, color="FFFFFF")
        h.fill = PatternFill("solid", fgColor=RENK_BOLUM)
        h.alignment = Alignment(vertical="center")
        self._birlestir(self.satir, 1, self.span)
        self.ws.row_dimensions[self.satir].height = 20
        self.satir += 1

    def alanlar(self, ciftler):
        for ad, deger in ciftler:
            if deger in ("", None):
                continue
            a = self.ws.cell(row=self.satir, column=1, value=ad)
            a.font = Font(bold=True)
            a.border = KENAR
            d = self.ws.cell(row=self.satir, column=2, value=deger)
            d.border = KENAR
            self._genislik_kaydet(1, ad)
            self._genislik_kaydet(2, deger)
            self.satir += 1

    def tablo(self, basliklar, satirlar):
        for sutun, baslik in enumerate(basliklar, 1):
            h = self.ws.cell(row=self.satir, column=sutun, value=baslik)
            h.font = Font(bold=True)
            h.fill = PatternFill("solid", fgColor=RENK_TABLO)
            h.border = KENAR
            h.alignment = Alignment(horizontal="center", wrap_text=True)
            self._genislik_kaydet(sutun, baslik)
        self.satir += 1
        for satir in satirlar:
            for sutun, deger in enumerate(satir, 1):
                h = self.ws.cell(row=self.satir, column=sutun, value=deger)
                h.border = KENAR
                self._genislik_kaydet(sutun, deger)
            self.satir += 1

    def not_yaz(self, metin):
        h = self.ws.cell(row=self.satir, column=1, value=metin)
        h.font = Font(italic=True, color="806000")
        self._birlestir(self.satir, 1, self.span)
        self.satir += 1

    def bosluk(self):
        self.satir += 1

    def bitir(self):
        for sutun, genislik in self.genislikler.items():
            self.ws.column_dimensions[get_column_letter(sutun)].width = min(max(genislik, 10), 45)


def _tablo_yaz(sayfa, kayitlar, sutunlar=None):
    if not kayitlar:
        return
    basliklar = sutunlar or list(kayitlar[0].keys())
    sayfa.tablo(basliklar, [[k.get(b, "") for b in basliklar] for k in kayitlar])


def rapor_yaz(yol, cihaz, veri, eksik, giris=None):
    wb = Workbook()
    ws = wb.active
    ws.title = "Yedek Raporu"
    en_genis = max([2] + [len(k[0].keys()) for k in (
        veri.get("ag"), veri.get("kameralar"), veri.get("diskler"),
        veri.get("disk_gruplari"), veri.get("raid")) if k])
    sayfa = RaporSayfasi(ws, span=en_genis)

    model = dict(veri.get("sistem", [])).get("Model", "") or cihaz.model
    sayfa.ana_baslik(
        "%s  —  %s" % (model or cihaz.marka, cihaz.ip),
        "%s kayıt cihazı yapılandırma yedeği  •  %s" % (
            veri.get("marka", cihaz.marka), dt.datetime.now().strftime("%d.%m.%Y %H:%M")),
        giris=giris)

    sayfa.bolum("CİHAZ BİLGİLERİ")
    sayfa.alanlar(veri.get("sistem", []))
    sayfa.bosluk()

    sayfa.bolum("AĞ AYARLARI (TCP/IP)")
    if veri.get("ag"):
        _tablo_yaz(sayfa, veri["ag"])
        sayfa.bosluk()
    if veri.get("ag_genel"):
        sayfa.alanlar(veri["ag_genel"])
    if not veri.get("ag") and not veri.get("ag_genel"):
        sayfa.not_yaz("Ağ ayarları alınamadı.")
    sayfa.bosluk()

    kameralar = veri.get("kameralar", [])
    bagli = sum(1 for k in kameralar if k.get("Bağlantı Durumu") == "Bağlı")
    baslik = "EKLİ KAMERALAR  (%d adet" % len(kameralar)
    baslik += (", %d bağlı)" % bagli) if any(k.get("Bağlantı Durumu") for k in kameralar) else ")"
    sayfa.bolum(baslik)
    if kameralar:
        _tablo_yaz(sayfa, kameralar)
    else:
        sayfa.not_yaz("Cihazda ekli kamera bulunamadı.")
    sayfa.bosluk()

    sayfa.bolum("DİSKLER  (%d adet)" % len(veri.get("diskler", [])))
    if veri.get("diskler"):
        _tablo_yaz(sayfa, veri["diskler"])
    else:
        sayfa.not_yaz("Disk bilgisi alınamadı.")
    sayfa.bosluk()

    sayfa.bolum("DİSK GRUPLARI / RAID")
    if veri.get("disk_gruplari"):
        _tablo_yaz(sayfa, veri["disk_gruplari"])
        sayfa.bosluk()
    if veri.get("raid"):
        _tablo_yaz(sayfa, veri["raid"])
    elif not veri.get("disk_gruplari"):
        sayfa.not_yaz("Disk grubu / RAID yapılandırması yok (cihaz desteklemiyor veya tanımlanmamış).")
    sayfa.bosluk()

    if eksik:
        sayfa.bolum("ALINAMAYAN BÖLÜMLER")
        for uyari in eksik:
            sayfa.not_yaz("• " + uyari)

    sayfa.bitir()
    ws.freeze_panes = "A4"
    wb.save(yol)
