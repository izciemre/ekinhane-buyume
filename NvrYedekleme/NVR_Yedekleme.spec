# -*- mode: python ; coding: utf-8 -*-
# Derleme:  pyinstaller --noconfirm NVR_Yedekleme.spec   → dist/NVR_Yedekleme/
# Ardından:  iscc build/kurulum.iss                       → dist/NVR_Yedekleme_Setup_<surum>.exe

GEREKSIZ = [
    "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickWidgets",
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebChannel",
    "PySide6.Qt3DCore", "PySide6.QtMultimedia", "PySide6.QtCharts", "PySide6.QtDataVisualization",
    "PySide6.QtPdf", "PySide6.QtSql", "PySide6.QtTest", "PySide6.QtOpenGL", "PySide6.QtSvg",
    "PySide6.QtBluetooth", "PySide6.QtPositioning", "PySide6.QtSerialPort", "PySide6.QtDesigner",
    "tkinter", "unittest", "pydoc", "PIL", "pytest",
]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[("nvr_yedekleme/gui/fontlar", "nvr_yedekleme/gui/fontlar"),
           ("assets/tise_logo.png", "assets")],
    hiddenimports=[],
    excludes=GEREKSIZ,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="NVR_Yedekleme",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon="assets/uygulama.ico",
    version="build/surum_bilgisi.txt",
)
# Klasör modu (onedir): Setup bu klasörü Program Files'a kurar. Tek dosya moduna göre
# daha hızlı açılır ve antivirüs yanlış alarmı daha azdır.
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="NVR_Yedekleme")
