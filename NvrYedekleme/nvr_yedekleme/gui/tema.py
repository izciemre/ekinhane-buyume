"""Sabit tema: her bilgisayarda (Windows sürümü / açık-koyu mod / DPI fark etmeksizin) aynı görünüm.

Fusion stili + sabit palet + QSS. Simgeler QPainter ile çizilir (emoji/sistem simgesi yok),
böylece Windows 10 ve 11'de birebir aynı görünür.
"""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPalette, QPen, QPixmap

# Tasarım dili: sıcak taş (Tailwind "stone") nötrler + tek marka vurgusu (TISE mercanı).
# Birincil butonlar koyu; mercan yalnızca seçili sekme, ilerleme, odak ve vurgu çizgisinde.
LACIVERT = "#1C1917"      # stone-900 — başlıklar / üst çubuk (ad geriye uyum için korunuyor)
MAVI = "#44403C"          # stone-700 — buton simgeleri
MAVI_ACIK = "#E7E5E4"     # seçim zemini (stone-200; kırmızı çakışma satırıyla karışmasın)
VURGU = "#EF2F5E"         # TISE mercanı
VURGU_KOYU = "#D41F4C"
ZEMIN = "#F5F5F4"         # stone-100
KART = "#FFFFFF"
KENARLIK = "#E7E5E4"      # stone-200
KENARLIK_KOYU = "#D6D3D1" # stone-300
METIN = "#1C1917"
METIN_SOLUK = "#78716C"   # stone-500
UST_CUBUK = "#1C1917"
UST_METIN = "#A8A29E"     # stone-400
YESIL = "#059669"
YESIL_ACIK = "#D1FAE5"
SARI = "#B45309"
SARI_ACIK = "#FEF3C7"
KIRMIZI = "#DC2626"
KIRMIZI_ACIK = "#FEE2E2"
DAHUA_RENK = "#EA580C"
HIK_RENK = "#0284C7"
MILESIGHT_RENK = "#DB2777"
NEUTRON_RENK = "#7C3AED"
XM_RENK = "#0D9488"
ONVIF_RENK = "#64748B"

QSS = f"""
* {{ font-family: "@YAZI@"; font-size: 10pt; color: {METIN}; }}
QLineEdit {{ lineedit-password-character: 8226; }}
QMainWindow, QWidget#icerik {{ background: {ZEMIN}; }}

/* üst çubuk */
QWidget#ustCubuk {{ background: {UST_CUBUK}; }}
QLabel#marka {{ color: white; font-size: 12pt; font-weight: 700; letter-spacing: 1px; }}
QLabel#uygulamaAdi {{ color: {UST_METIN}; font-size: 10pt; }}
QLabel#uygulamaAlt {{ color: #78716C; font-size: 8.5pt; }}
QFrame#ayrac {{ background: #44403C; }}
QPushButton#nav {{
    background: transparent; color: {UST_METIN}; border: none; border-radius: 0;
    border-bottom: 2px solid transparent; padding: 0 14px; min-height: 52px; font-size: 10pt;
}}
QPushButton#nav:hover {{ color: white; }}
QPushButton#nav:checked {{ color: white; border-bottom: 2px solid {VURGU}; }}

/* sayfa başlığı */
QFrame#baslikCizgi {{ background: {VURGU}; border: none; }}
QLabel#sayfaBaslik {{ font-size: 18pt; font-weight: 700; color: {METIN}; letter-spacing: -0.3px; }}
QLabel#sayfaAlt {{ color: {METIN_SOLUK}; }}
QLabel#kartBaslik {{ font-size: 10.5pt; font-weight: 700; color: {METIN}; }}
QLabel#soluk {{ color: {METIN_SOLUK}; }}
QLabel#bos {{ color: {METIN_SOLUK}; font-size: 11pt; }}
QFrame#kart {{ background: {KART}; border: 1px solid {KENARLIK}; border-radius: 8px; }}
QFrame#banner {{ background: {SARI_ACIK}; border: none; border-left: 3px solid #F59E0B; border-radius: 4px; }}
QFrame#bannerHata {{ background: {KIRMIZI_ACIK}; border: none; border-left: 3px solid {KIRMIZI}; border-radius: 4px; }}
QFrame#bannerOk {{ background: {YESIL_ACIK}; border: none; border-left: 3px solid {YESIL}; border-radius: 4px; }}

/* butonlar: ikincil beyaz, birincil koyu */
QPushButton {{
    background: white; border: 1px solid {KENARLIK_KOYU}; border-radius: 6px;
    padding: 7px 14px; min-height: 18px;
}}
QPushButton:hover {{ background: #FAFAF9; border-color: #A8A29E; }}
QPushButton:pressed {{ background: {KENARLIK}; }}
QPushButton:disabled {{ color: #A8A29E; background: #FAFAF9; border-color: {KENARLIK}; }}
QPushButton#birincil {{ background: {METIN}; color: white; border: 1px solid {METIN}; font-weight: 700; }}
QPushButton#birincil:hover {{ background: #44403C; border-color: #44403C; }}
QPushButton#birincil:pressed {{ background: #0C0A09; }}
QPushButton#birincil:disabled {{ background: #D6D3D1; border-color: #D6D3D1; color: #F5F5F4; }}
QPushButton#tehlike {{ color: {KIRMIZI}; }}
QPushButton#tehlike:hover {{ background: {KIRMIZI_ACIK}; border-color: #FCA5A5; }}

/* giriş alanları */
QLineEdit, QSpinBox, QTimeEdit, QComboBox, QPlainTextEdit {{
    background: white; border: 1px solid {KENARLIK_KOYU}; border-radius: 6px; padding: 6px 8px;
    selection-background-color: {VURGU};
}}
QLineEdit:focus, QSpinBox:focus, QTimeEdit:focus, QComboBox:focus {{ border: 1px solid {VURGU}; }}
QSpinBox, QTimeEdit {{ padding: 6px 26px 6px 8px; }}
QSpinBox::up-button, QTimeEdit::up-button {{
    subcontrol-origin: border; subcontrol-position: top right; width: 22px;
    border-left: 1px solid {KENARLIK}; border-top-right-radius: 6px; background: #FAFAF9;
}}
QSpinBox::down-button, QTimeEdit::down-button {{
    subcontrol-origin: border; subcontrol-position: bottom right; width: 22px;
    border-left: 1px solid {KENARLIK}; border-bottom-right-radius: 6px; background: #FAFAF9;
}}
QSpinBox::up-button:hover, QTimeEdit::up-button:hover,
QSpinBox::down-button:hover, QTimeEdit::down-button:hover {{ background: {ZEMIN}; }}
QSpinBox::up-arrow, QTimeEdit::up-arrow {{ image: url(@OK_YUKARI@); width: 10px; height: 10px; }}
QSpinBox::down-arrow, QTimeEdit::down-arrow {{ image: url(@OK_ASAGI@); width: 10px; height: 10px; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{ image: url(@OK_ASAGI@); width: 10px; height: 10px; }}
QComboBox QAbstractItemView {{ background: white; border: 1px solid {KENARLIK}; selection-background-color: {MAVI_ACIK}; selection-color: {METIN}; }}
QPlainTextEdit#log {{ font-family: "@MONO@"; font-size: 9pt; background: #1C1917; color: #D6D3D1; border: none; border-radius: 6px; padding: 10px; }}

/* tablolar: zeminsiz başlık, ince çizgiler */
QTableWidget {{
    background: white; border: 1px solid {KENARLIK}; border-radius: 8px;
    gridline-color: #F5F5F4; selection-background-color: {MAVI_ACIK}; selection-color: {METIN};
    alternate-background-color: #FAFAF9;
}}
QHeaderView::section {{
    background: white; color: {METIN_SOLUK}; font-weight: 700; font-size: 8.5pt; border: none;
    border-bottom: 1px solid {KENARLIK_KOYU}; padding: 8px 6px;
}}
QTableWidget::item {{ padding: 4px; }}
QProgressBar {{ background: {KENARLIK}; border: none; border-radius: 2px; max-height: 4px; text-align: center; color: transparent; }}
QProgressBar::chunk {{ background: {VURGU}; border-radius: 2px; }}
QCheckBox {{ spacing: 7px; }}
QScrollArea {{ border: none; background: transparent; }}
QMenu {{ background: white; border: 1px solid {KENARLIK_KOYU}; border-radius: 6px; padding: 4px; }}
QMenu::item {{ padding: 7px 16px 7px 10px; border-radius: 4px; }}
QMenu::item:selected {{ background: {ZEMIN}; color: {METIN}; }}
QToolTip {{ background: {METIN}; color: white; border: none; padding: 5px 8px; }}
QTabWidget::pane {{ border: none; }}
QStatusBar {{ background: white; border-top: 1px solid {KENARLIK}; color: {METIN_SOLUK}; }}
"""


def uygula(app):
    app.setStyle("Fusion")
    try:
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    except AttributeError:
        pass
    p = QPalette()
    for rol, renk in [(QPalette.Window, ZEMIN), (QPalette.WindowText, METIN), (QPalette.Base, KART),
                      (QPalette.AlternateBase, "#FAFAF9"), (QPalette.Text, METIN),
                      (QPalette.Button, KART), (QPalette.ButtonText, METIN),
                      (QPalette.Highlight, VURGU), (QPalette.HighlightedText, "#FFFFFF"),
                      (QPalette.ToolTipBase, LACIVERT), (QPalette.ToolTipText, "#FFFFFF"),
                      (QPalette.PlaceholderText, "#A8A29E")]:
        p.setColor(rol, QColor(renk))
    app.setPalette(p)
    yazi, mono = yazi_tiplerini_yukle()
    font = QFont(yazi, 10)
    font.setStyleHint(QFont.SansSerif)
    font.setHintingPreference(QFont.PreferNoHinting)  # DPI'dan bağımsız aynı metin genişliği
    app.setFont(font)
    yukari, asagi = _ok_resimleri()
    app.setStyleSheet(QSS.replace("@OK_YUKARI@", yukari).replace("@OK_ASAGI@", asagi)
                      .replace("@YAZI@", yazi).replace("@MONO@", mono))


def yazi_tiplerini_yukle():
    """Uygulamaya gömülü Noto Sans yazı tiplerini yükler (sistem yazı tipine bağımlılık yok)."""
    import os
    from PySide6.QtGui import QFontDatabase
    klasor = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fontlar")
    aileler = {}
    if os.path.isdir(klasor):
        for ad in sorted(os.listdir(klasor)):
            if ad.lower().endswith(".ttf"):
                kimlik = QFontDatabase.addApplicationFont(os.path.join(klasor, ad))
                for aile in QFontDatabase.applicationFontFamilies(kimlik):
                    aileler[aile] = True
    yazi = "Noto Sans" if "Noto Sans" in aileler else "Segoe UI"
    mono = "Noto Sans Mono" if "Noto Sans Mono" in aileler else "Consolas"
    return yazi, mono


def _ok_resimleri():
    """QSS'te kullanılacak ok simgelerini geçici klasöre PNG olarak yazar."""
    import os
    import tempfile
    klasor = os.path.join(tempfile.gettempdir(), "nvr_yedekleme_tema")
    os.makedirs(klasor, exist_ok=True)
    yollar = []
    for ad, noktalar in (("yukari", [(5, 15), (12, 8), (19, 15)]),
                         ("asagi", [(5, 9), (12, 16), (19, 9)])):
        pm = QPixmap(48, 48)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(2, 2)
        p.setPen(_kalem(METIN_SOLUK, 2.4))
        for (x1, y1), (x2, y2) in zip(noktalar, noktalar[1:]):
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
        p.end()
        yol = os.path.join(klasor, "ok_%s.png" % ad)
        pm.save(yol)
        yollar.append(yol.replace("\\", "/"))
    return yollar


# --------------------------------------------------------------------------- simgeler

def _kalem(renk, kalinlik=1.8):
    pen = QPen(QColor(renk), kalinlik)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def simge(ad, renk="#FFFFFF", boyut=20):
    """24x24 ızgarada çizilmiş basit çizgi simgeler."""
    pm = QPixmap(boyut * 2, boyut * 2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(boyut * 2 / 24.0, boyut * 2 / 24.0)
    p.setPen(_kalem(renk))
    p.setBrush(Qt.NoBrush)
    if ad == "tarama":
        p.drawEllipse(QPointF(12, 12), 9, 9)
        p.drawEllipse(QPointF(12, 12), 5, 5)
        p.drawLine(QPointF(12, 12), QPointF(18.4, 5.6))
        p.setBrush(QColor(renk)); p.drawEllipse(QPointF(12, 12), 1.4, 1.4)
    elif ad == "islem":
        p.drawRoundedRect(QRectF(3, 4, 18, 16), 2.5, 2.5)
        p.drawLine(QPointF(7, 15), QPointF(10, 11)); p.drawLine(QPointF(10, 11), QPointF(13, 13))
        p.drawLine(QPointF(13, 13), QPointF(17, 8))
    elif ad == "gecmis":
        p.drawEllipse(QPointF(12, 12), 9, 9)
        p.drawLine(QPointF(12, 7), QPointF(12, 12)); p.drawLine(QPointF(12, 12), QPointF(15.5, 14))
    elif ad == "otomatik":
        p.drawRoundedRect(QRectF(3.5, 5, 17, 15), 2.5, 2.5)
        p.drawLine(QPointF(3.5, 9.5), QPointF(20.5, 9.5))
        p.drawLine(QPointF(8, 3), QPointF(8, 6.5)); p.drawLine(QPointF(16, 3), QPointF(16, 6.5))
        p.drawLine(QPointF(9, 14.5), QPointF(11, 16.5)); p.drawLine(QPointF(11, 16.5), QPointF(15, 12.5))
    elif ad == "ayarlar":
        yol = QPainterPath()
        import math
        for i in range(16):
            a = math.pi * 2 * i / 16
            r = 9 if i % 2 == 0 else 7
            x, y = 12 + r * math.cos(a), 12 + r * math.sin(a)
            (yol.moveTo if i == 0 else yol.lineTo)(x, y)
        yol.closeSubpath()
        p.drawPath(yol)
        p.drawEllipse(QPointF(12, 12), 3, 3)
    elif ad == "ekle":
        p.drawLine(QPointF(12, 5), QPointF(12, 19)); p.drawLine(QPointF(5, 12), QPointF(19, 12))
    elif ad == "yedek":
        p.drawLine(QPointF(12, 4), QPointF(12, 15)); p.drawLine(QPointF(7.5, 10.5), QPointF(12, 15))
        p.drawLine(QPointF(16.5, 10.5), QPointF(12, 15)); p.drawLine(QPointF(5, 19.5), QPointF(19, 19.5))
    elif ad == "klasor":
        yol = QPainterPath(); yol.moveTo(3, 7); yol.lineTo(9, 7); yol.lineTo(11, 9); yol.lineTo(21, 9)
        yol.lineTo(21, 19); yol.lineTo(3, 19); yol.closeSubpath(); p.drawPath(yol)
    elif ad == "goz":
        yol = QPainterPath(); yol.moveTo(2.5, 12); yol.quadTo(12, 3, 21.5, 12); yol.quadTo(12, 21, 2.5, 12)
        p.drawPath(yol); p.drawEllipse(QPointF(12, 12), 3, 3)
    elif ad == "yenile":
        p.drawArc(QRectF(4.5, 4.5, 15, 15), 40 * 16, 280 * 16)
        p.drawLine(QPointF(18.2, 4.5), QPointF(18.2, 8.6)); p.drawLine(QPointF(18.2, 8.6), QPointF(14.2, 8.6))
    elif ad == "excel":
        p.drawRoundedRect(QRectF(4, 3, 16, 18), 2, 2)
        p.drawLine(QPointF(8.5, 8.5), QPointF(15.5, 15.5)); p.drawLine(QPointF(15.5, 8.5), QPointF(8.5, 15.5))
    elif ad == "sil":
        p.drawLine(QPointF(5, 7), QPointF(19, 7)); p.drawLine(QPointF(10, 4), QPointF(14, 4))
        p.drawRoundedRect(QRectF(7, 7, 10, 13), 1.5, 1.5)
    elif ad == "tamam":
        p.setPen(_kalem(renk, 2.4))
        p.drawLine(QPointF(5, 12.5), QPointF(10, 17)); p.drawLine(QPointF(10, 17), QPointF(19, 7))
    elif ad == "hata":
        p.setPen(_kalem(renk, 2.4))
        p.drawLine(QPointF(7, 7), QPointF(17, 17)); p.drawLine(QPointF(17, 7), QPointF(7, 17))
    elif ad == "bekle":
        p.drawEllipse(QPointF(12, 12), 8, 8)
    elif ad == "ara":  # büyüteç
        p.drawEllipse(QPointF(10.5, 10.5), 6, 6)
        p.drawLine(QPointF(15, 15), QPointF(20, 20))
    elif ad == "ag":  # bağlı üç düğüm (ağ / IP)
        p.drawRoundedRect(QRectF(9, 3, 6, 5), 1, 1)
        p.drawRoundedRect(QRectF(3, 16, 6, 5), 1, 1); p.drawRoundedRect(QRectF(15, 16, 6, 5), 1, 1)
        p.drawLine(QPointF(12, 8), QPointF(12, 12)); p.drawLine(QPointF(6, 12), QPointF(18, 12))
        p.drawLine(QPointF(6, 12), QPointF(6, 16)); p.drawLine(QPointF(18, 12), QPointF(18, 16))
    elif ad == "mail":  # zarf
        p.drawRoundedRect(QRectF(3, 6, 18, 13), 2, 2)
        p.drawLine(QPointF(3.8, 7), QPointF(12, 13)); p.drawLine(QPointF(12, 13), QPointF(20.2, 7))
    elif ad == "ping":  # yayılan sinyal
        p.setBrush(QColor(renk)); p.drawEllipse(QPointF(12, 15), 1.8, 1.8); p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(7, 10, 10, 10), 30 * 16, 120 * 16)
        p.drawArc(QRectF(3, 6, 18, 18), 30 * 16, 120 * 16)
    elif ad == "web":  # küre
        p.drawEllipse(QPointF(12, 12), 9, 9)
        p.drawEllipse(QRectF(8, 3, 8, 18))
        p.drawLine(QPointF(3, 12), QPointF(21, 12))
    elif ad == "dur":
        p.setBrush(QColor(renk)); p.drawRoundedRect(QRectF(7, 7, 10, 10), 1.5, 1.5)
    elif ad == "kalkan":
        yol = QPainterPath(); yol.moveTo(12, 3); yol.lineTo(20, 6); yol.lineTo(20, 12)
        yol.quadTo(20, 18, 12, 21); yol.quadTo(4, 18, 4, 12); yol.lineTo(4, 6); yol.closeSubpath()
        p.drawPath(yol)
    p.end()
    pm.setDevicePixelRatio(2.0)
    return QIcon(pm)


MARKA_ADI = "TISE"


def logo_dosyasi():
    """Gerçek TISE logosu (assets/tise_logo.png) — kurulumda ve çalışırken aranır.

    Bu dosyayı değiştirmeniz yeterli; kod değişmez. PNG (şeffaf zemin) önerilir.
    """
    import os
    import sys
    adaylar = []
    if getattr(sys, "frozen", False):
        adaylar.append(os.path.join(getattr(sys, "_MEIPASS", ""), "assets", "tise_logo.png"))
        adaylar.append(os.path.join(os.path.dirname(sys.executable), "assets", "tise_logo.png"))
    kok = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    adaylar.append(os.path.join(kok, "assets", "tise_logo.png"))
    for yol in adaylar:
        if yol and os.path.exists(yol):
            return yol
    return None


def _tise_rozet(boyut):
    """Gerçek logo yoksa kullanılan çizili TISE rozeti (lacivert kare + 'TISE')."""
    from PySide6.QtGui import QFont
    pm = QPixmap(boyut, boyut)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    s = boyut / 64.0
    p.scale(s, s)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(LACIVERT))
    p.drawRoundedRect(QRectF(2, 2, 60, 60), 14, 14)
    # alt vurgu şeridi
    p.setBrush(QColor(VURGU))
    p.drawRoundedRect(QRectF(2, 48, 60, 14), 14, 14)
    p.drawRect(QRectF(2, 48, 60, 7))
    # TISE yazısı
    font = QFont("Noto Sans", 19)
    font.setBold(True)
    font.setLetterSpacing(QFont.PercentageSpacing, 96)
    p.setFont(font)
    p.setPen(QColor("#FFFFFF"))
    p.drawText(QRectF(2, 4, 60, 44), Qt.AlignCenter, "TISE")
    p.end()
    return pm


def uygulama_simgesi_pixmap(boyut=256):
    """Uygulama/kurulum logosu: gerçek TISE logosu varsa o, yoksa çizili TISE rozeti."""
    yol = logo_dosyasi()
    if yol:
        kaynak = QPixmap(yol)
        if not kaynak.isNull():
            return kaynak.scaled(boyut, boyut, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    return _tise_rozet(boyut)


def uygulama_simgesi():
    ikon = QIcon()
    for b in (16, 24, 32, 48, 64, 128, 256):
        ikon.addPixmap(uygulama_simgesi_pixmap(b))
    return ikon


MARKA_RENKLERI = {"Dahua": DAHUA_RENK, "Neutron": DAHUA_RENK, "Amcrest": DAHUA_RENK,
                  "Hikvision": HIK_RENK, "Milesight": MILESIGHT_RENK, "Xiongmai": XM_RENK}


def marka_rengi(marka):
    return MARKA_RENKLERI.get(marka, ONVIF_RENK)
