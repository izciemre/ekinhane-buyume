"""Müşteriye verilebilecek tek/çok sayfalık PDF özet raporu (fpdf2).

Türkçe karakterler için uygulamaya gömülü Noto Sans yazı tipini kullanır.
"""

import datetime as dt
import os

from fpdf import FPDF

from . import analiz

LACIVERT = (31, 56, 100)
MAVI = (46, 92, 138)
ACIK = (217, 226, 243)
GRI = (100, 116, 139)
KIRMIZI = (220, 38, 38)
SARI = (180, 83, 9)
YESIL = (22, 163, 74)

_FONT_KLASOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gui", "fontlar")


class _PDF(FPDF):
    def __init__(self, baslik_alt):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.baslik_alt = baslik_alt
        self.set_auto_page_break(True, margin=18)
        self.set_margins(14, 14, 14)
        self.add_font("Noto", "", os.path.join(_FONT_KLASOR, "NotoSans-Regular.ttf"))
        self.add_font("Noto", "B", os.path.join(_FONT_KLASOR, "NotoSans-Bold.ttf"))
        self.add_font("Noto", "I", os.path.join(_FONT_KLASOR, "NotoSans-Italic.ttf"))

    def footer(self):
        self.set_y(-14)
        self.set_font("Noto", "I", 8)
        self.set_text_color(*GRI)
        self.cell(0, 6, "TISE NVR Yedekleme  •  %s  •  Sayfa %d" % (self.baslik_alt, self.page_no()),
                  align="C")


def _bolum(pdf, metin):
    pdf.ln(3)
    pdf.set_fill_color(*MAVI)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Noto", "B", 11)
    pdf.cell(0, 8, "  " + metin, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1.5)


def _alanlar(pdf, ciftler):
    pdf.set_font("Noto", "", 10)
    for ad, deger in ciftler:
        if deger in ("", None):
            continue
        pdf.set_text_color(*GRI)
        pdf.set_font("Noto", "B", 10)
        pdf.cell(55, 7, str(ad))
        pdf.set_text_color(30, 41, 59)
        pdf.set_font("Noto", "", 10)
        pdf.multi_cell(0, 7, str(deger), new_x="LMARGIN", new_y="NEXT")


def _tablo(pdf, basliklar, satirlar, genislikler):
    pdf.set_font("Noto", "B", 8.5)
    pdf.set_fill_color(*ACIK)
    pdf.set_text_color(*LACIVERT)
    for b, g in zip(basliklar, genislikler):
        pdf.cell(g, 7, str(b), border=1, fill=True, align="C")
    pdf.ln()
    pdf.set_font("Noto", "", 8.5)
    pdf.set_text_color(30, 41, 59)
    for i, satir in enumerate(satirlar):
        if pdf.will_page_break(7):
            pdf.add_page()
            pdf.set_font("Noto", "B", 8.5)
            pdf.set_fill_color(*ACIK)
            pdf.set_text_color(*LACIVERT)
            for b, g in zip(basliklar, genislikler):
                pdf.cell(g, 7, str(b), border=1, fill=True, align="C")
            pdf.ln()
            pdf.set_font("Noto", "", 8.5)
            pdf.set_text_color(30, 41, 59)
        pdf.set_fill_color(250, 251, 253) if i % 2 else pdf.set_fill_color(255, 255, 255)
        for deger, g in zip(satir, genislikler):
            metin = str(deger)
            if pdf.get_string_width(metin) > g - 2:
                while metin and pdf.get_string_width(metin + "…") > g - 2:
                    metin = metin[:-1]
                metin += "…"
            pdf.cell(g, 6.5, metin, border=1, fill=True)
        pdf.ln()


def _sutunlar(kayitlar, basliklar, toplam_genislik):
    """Sütun genişliklerini içeriğe göre dağıtır."""
    if not kayitlar:
        return [toplam_genislik / max(len(basliklar), 1)] * len(basliklar)
    uzunluk = []
    for b in basliklar:
        en = max([len(str(b))] + [len(str(k.get(b, ""))) for k in kayitlar])
        uzunluk.append(max(en, 4))
    toplam = sum(uzunluk)
    return [toplam_genislik * u / toplam for u in uzunluk]


def pdf_yaz(yol, cihaz, veri, firma="", giris=None):
    model = dict(veri.get("sistem", [])).get("Model", "") or cihaz.model or cihaz.marka
    pdf = _PDF("%s  %s" % (veri.get("marka", cihaz.marka), cihaz.ip))
    pdf.set_title("NVR Yedek Raporu - %s" % cihaz.ip)
    pdf.add_page()

    # Başlık bandı
    pdf.set_fill_color(*LACIVERT)
    pdf.rect(0, 0, 210, 26, "F")
    pdf.set_xy(14, 6)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Noto", "B", 16)
    pdf.cell(0, 8, "NVR Yapılandırma Yedek Raporu", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(14)
    pdf.set_font("Noto", "", 10)
    alt = "%s  —  %s" % (model, cihaz.ip)
    if firma:
        alt = "%s     |     %s" % (firma, alt)
    pdf.cell(0, 6, alt)
    pdf.set_y(30)
    pdf.set_text_color(*GRI)
    pdf.set_font("Noto", "I", 9)
    pdf.cell(0, 5, "%s kayıt cihazı  •  Rapor tarihi: %s"
             % (veri.get("marka", cihaz.marka), dt.datetime.now().strftime("%d.%m.%Y %H:%M")),
             new_x="LMARGIN", new_y="NEXT")

    # Sağlık durumu kutusu
    en_kotu, uyarilar = analiz.saglik_ozeti(veri)
    renk = {"hata": KIRMIZI, "uyari": SARI, "bilgi": YESIL}[en_kotu]
    baslik = {"hata": "DİKKAT GEREKTİREN DURUM VAR", "uyari": "UYARILAR VAR",
              "bilgi": "DURUM NORMAL"}[en_kotu]
    pdf.ln(2)
    pdf.set_fill_color(*renk)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Noto", "B", 10)
    pdf.cell(0, 7, "  " + baslik, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(30, 41, 59)
    pdf.set_font("Noto", "", 9)
    for onem, metin in uyarilar:
        im = {"hata": "[!]", "uyari": "[!]", "bilgi": "[OK]"}[onem]
        pdf.multi_cell(0, 5.5, "%s %s" % (im, metin), new_x="LMARGIN", new_y="NEXT")

    if giris:
        _bolum(pdf, "KAYIT CİHAZI GİRİŞİ")
        _alanlar(pdf, [("Kullanıcı Adı", giris.get("kullanici", "")),
                       ("Şifre", giris.get("sifre", ""))])

    _bolum(pdf, "CİHAZ BİLGİLERİ")
    _alanlar(pdf, veri.get("sistem", []))

    if veri.get("ag"):
        _bolum(pdf, "AĞ AYARLARI")
        basliklar = ["NIC Adı", "IP Adresi", "Alt Ağ Maskesi", "Varsayılan Ağ Geçidi",
                     "MAC Adresi", "IP Alma Yöntemi"]
        g = _sutunlar(veri["ag"], basliklar, 182)
        _tablo(pdf, basliklar, [[k.get(b, "") for b in basliklar] for k in veri["ag"]], g)
    if veri.get("ag_genel"):
        _alanlar(pdf, veri["ag_genel"])

    kameralar = veri.get("kameralar", [])
    bagli = sum(1 for k in kameralar if k.get("Bağlantı Durumu") == "Bağlı")
    _bolum(pdf, "EKLİ KAMERALAR  (%d adet%s)"
           % (len(kameralar), (", %d bağlı" % bagli) if any(k.get("Bağlantı Durumu") for k in kameralar) else ""))
    if kameralar:
        basliklar = ["Kanal", "Kamera Adı", "IP Adresi", "Port", "Bağlantı Durumu", "Protokol",
                     "Cihaz Tipi"]
        basliklar = [b for b in basliklar if any(k.get(b) for k in kameralar)]
        g = _sutunlar(kameralar, basliklar, 182)
        _tablo(pdf, basliklar, [[k.get(b, "") for b in basliklar] for k in kameralar], g)
    else:
        pdf.set_font("Noto", "I", 9)
        pdf.set_text_color(*GRI)
        pdf.cell(0, 6, "Cihazda ekli kamera bulunamadı.", new_x="LMARGIN", new_y="NEXT")

    if veri.get("diskler"):
        _bolum(pdf, "DİSKLER  (%d adet)" % len(veri["diskler"]))
        basliklar = ["No", "Disk Adı", "Sağlık Durumu", "Toplam Alan", "Kullanılan", "Boş Alan"]
        basliklar = [b for b in basliklar if any(str(d.get(b, "")) for d in veri["diskler"])]
        g = _sutunlar(veri["diskler"], basliklar, 182)
        _tablo(pdf, basliklar, [[d.get(b, "") for b in basliklar] for d in veri["diskler"]], g)

    if veri.get("raid"):
        _bolum(pdf, "RAID")
        basliklar = ["RAID No", "Ad", "Seviye", "Durum", "Kapasite"]
        g = _sutunlar(veri["raid"], basliklar, 182)
        _tablo(pdf, basliklar, [[r.get(b, "") for b in basliklar] for r in veri["raid"]], g)

    pdf.output(yol)
    return yol
