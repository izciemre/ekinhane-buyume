"""Güvenli saklama — Windows DPAPI (makine kapsamı).

NVR şifreleri ve mail API anahtarı gibi gizli bilgileri o bilgisayara bağlı olarak
şifreler; şifreli veri başka bir makineye kopyalansa çözülemez.

Makine kapsamı (CRYPTPROTECT_LOCAL_MACHINE) kullanılır, çünkü aylık otomatik görev
SYSTEM hesabıyla çalışır ve kurulumu yapan kullanıcının şifrelediği veriyi
çözebilmesi gerekir. Eski sürümün (v3) kaydettiği "dpapi:" değerleriyle uyumludur.
"""

import base64
import json
import os
import sys

CRYPTPROTECT_UI_FORBIDDEN = 0x1
CRYPTPROTECT_LOCAL_MACHINE = 0x4
_ONEK = "dpapi:"
_TEST_ONEK = "b64:"  # Windows dışı (yalnızca geliştirme/test) — gerçek şifreleme DEĞİL

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    def _blob(veri):
        tampon = ctypes.create_string_buffer(veri, len(veri))
        return DATA_BLOB(len(veri), ctypes.cast(tampon, ctypes.POINTER(ctypes.c_char))), tampon

    def _blob_oku(blob):
        return ctypes.string_at(blob.pbData, blob.cbData)

    def sifrele(metin):
        girdi, _tampon = _blob((metin or "").encode("utf-8"))
        cikti = DATA_BLOB()
        bayrak = CRYPTPROTECT_LOCAL_MACHINE | CRYPTPROTECT_UI_FORBIDDEN
        ok = ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(girdi), "nvr", None, None, None, bayrak, ctypes.byref(cikti))
        if not ok:
            raise OSError("DPAPI şifreleme başarısız (CryptProtectData)")
        try:
            return base64.b64encode(_blob_oku(cikti)).decode("ascii")
        finally:
            ctypes.windll.kernel32.LocalFree(cikti.pbData)

    def coz(b64metin):
        girdi, _tampon = _blob(base64.b64decode(b64metin))
        cikti = DATA_BLOB()
        bayrak = CRYPTPROTECT_LOCAL_MACHINE | CRYPTPROTECT_UI_FORBIDDEN
        ok = ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(girdi), None, None, None, None, bayrak, ctypes.byref(cikti))
        if not ok:
            raise OSError("DPAPI çözme başarısız — veri bu makinede şifrelenmemiş olabilir")
        try:
            return _blob_oku(cikti).decode("utf-8")
        finally:
            ctypes.windll.kernel32.LocalFree(cikti.pbData)


def gizle(metin):
    if not metin:
        return ""
    if sys.platform == "win32":
        return _ONEK + sifrele(metin)
    return _TEST_ONEK + base64.b64encode(metin.encode("utf-8")).decode("ascii")


def ac(deger):
    if isinstance(deger, str):
        if deger.startswith(_ONEK):
            return coz(deger[len(_ONEK):])
        if deger.startswith(_TEST_ONEK):
            return base64.b64decode(deger[len(_TEST_ONEK):]).decode("utf-8")
    return deger


def gizli_mi(deger):
    return isinstance(deger, str) and deger.startswith((_ONEK, _TEST_ONEK))


def yapilandirma_oku(yol):
    if not os.path.exists(yol):
        return {}
    try:
        with open(yol, encoding="utf-8-sig") as dosya:
            veri = json.load(dosya)
        return veri if isinstance(veri, dict) else {}
    except (ValueError, OSError):
        return {}


def yapilandirma_yaz(yol, veri):
    gecici = yol + ".tmp"
    with open(gecici, "w", encoding="utf-8") as dosya:
        json.dump(veri, dosya, ensure_ascii=False, indent=2)
    os.replace(gecici, yol)
