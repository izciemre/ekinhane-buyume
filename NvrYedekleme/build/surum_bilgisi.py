"""PyInstaller için Windows sürüm bilgisi (exe → Özellikler → Ayrıntılar)."""
import os
import re

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(KOK, "nvr_yedekleme", "__init__.py"), encoding="utf-8") as f:
    surum = re.search(r'SURUM = "([\d.]+)"', f.read()).group(1)
parca = (surum.split(".") + ["0"] * 4)[:4]
dortlu = ", ".join(parca)
metin = """VSVersionInfo(
  ffi=FixedFileInfo(filevers=(%(d)s), prodvers=(%(d)s), mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('041F04B0', [
      StringStruct('CompanyName', 'TISE'),
      StringStruct('FileDescription', 'TISE NVR Yedekleme - Dahua & Hikvision yapilandirma yedegi'),
      StringStruct('FileVersion', '%(s)s'),
      StringStruct('InternalName', 'NVR_Yedekleme'),
      StringStruct('OriginalFilename', 'NVR_Yedekleme.exe'),
      StringStruct('ProductName', 'TISE NVR Yedekleme'),
      StringStruct('ProductVersion', '%(s)s')])]),
    VarFileInfo([VarStruct('Translation', [1055, 1200])])
  ]
)
""" % {"d": dortlu, "s": surum}
with open(os.path.join(KOK, "build", "surum_bilgisi.txt"), "w", encoding="utf-8") as f:
    f.write(metin)
print("Sürüm:", surum)
