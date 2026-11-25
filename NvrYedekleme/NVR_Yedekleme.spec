# -*- mode: python ; coding: utf-8 -*-
# Derleme:  pyinstaller --noconfirm NVR_Yedekleme.spec   (önce build/*.py betikleri)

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
    datas=[],
    hiddenimports=["nvr_yedekleme._gomulu"],
    excludes=GEREKSIZ,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="NVR_Yedekleme",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon="assets/uygulama.ico",
    version="build/surum_bilgisi.txt",
)
