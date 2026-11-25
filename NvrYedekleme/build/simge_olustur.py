"""assets/uygulama.ico dosyasını uygulamanın kendi çizim kodundan üretir."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)

from PySide6.QtGui import QGuiApplication  # noqa: E402

from nvr_yedekleme.gui.tema import uygulama_simgesi_pixmap  # noqa: E402

app = QGuiApplication([])
hedef = os.path.join(KOK, "assets", "uygulama.ico")
from PIL import Image  # noqa: E402

pm = uygulama_simgesi_pixmap(256)
png = os.path.join(KOK, "assets", "uygulama.png")
pm.save(png, "PNG")
Image.open(png).save(hedef, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("yazildi:", hedef)
