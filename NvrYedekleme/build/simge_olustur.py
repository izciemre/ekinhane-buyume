"""assets/uygulama.ico dosyasını TISE logosundan üretir.

Logo kaynağı: assets/tise_logo.png (varsa). Yoksa çizili TISE rozeti kullanılır.
Gerçek TISE logosunu koymak için: assets/tise_logo.png dosyasını değiştirip bu betiği
(veya build/derle.bat'ı) yeniden çalıştırın.
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)

from PySide6.QtGui import QFontDatabase, QGuiApplication  # noqa: E402

app = QGuiApplication([])
# TISE rozetindeki yazının her yerde aynı olması için gömülü yazı tipini yükle
_f = os.path.join(KOK, "nvr_yedekleme", "gui", "fontlar", "NotoSans-Bold.ttf")
if os.path.exists(_f):
    QFontDatabase.addApplicationFont(_f)

from nvr_yedekleme.gui.tema import uygulama_simgesi_pixmap  # noqa: E402

from PIL import Image  # noqa: E402

os.makedirs(os.path.join(KOK, "assets"), exist_ok=True)
png = os.path.join(KOK, "assets", "uygulama.png")
uygulama_simgesi_pixmap(256).save(png, "PNG")
ico = os.path.join(KOK, "assets", "uygulama.ico")
Image.open(png).save(ico, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                                 (128, 128), (256, 256)])
print("yazildi:", ico, "(kaynak: %s)" % ("assets/tise_logo.png" if os.path.exists(
    os.path.join(KOK, "assets", "tise_logo.png")) else "cizili TISE rozeti"))
