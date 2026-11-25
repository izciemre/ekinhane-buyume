"""Programın veri klasörü (yapılandırma, yedekler, log, mail kuyruğu).

Öncelik:
  1) Komut satırında --veri "<klasör>" verilmişse o (zamanlanmış görev bunu kullanır).
  2) Exe'nin bulunduğu klasör yazılabilirse orası (taşınabilir kullanım, eski sürümle aynı).
  3) Değilse  C:\\ProgramData\\NVR Yedekleme  (Windows) / ~/.nvr_yedekleme (diğer).
"""

import os
import sys

YEDEK_KOK = "nvr_yedekler"
SIFRE_DOSYASI = "kamera_sifreleri.json"
YAPILANDIRMA = "nvr_yapilandirma.json"
KUYRUK = "mail_kuyrugu"
LOG_DOSYASI = "hata_kaydi.log"

_veri_klasoru = None


def program_klasoru():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _yazilabilir(klasor):
    try:
        os.makedirs(klasor, exist_ok=True)
        deneme = os.path.join(klasor, ".yazma_denemesi")
        with open(deneme, "w") as d:
            d.write("x")
        os.remove(deneme)
        return True
    except OSError:
        return False


def _arguman_klasoru():
    argv = sys.argv
    if "--veri" in argv:
        i = argv.index("--veri")
        if i + 1 < len(argv):
            return argv[i + 1]
    return None


def yedek_klasoru_alternatif():
    if sys.platform == "win32":
        kok = os.environ.get("ProgramData") or r"C:\ProgramData"
        return os.path.join(kok, "NVR Yedekleme")
    return os.path.join(os.path.expanduser("~"), ".nvr_yedekleme")


def veri_klasoru():
    global _veri_klasoru
    if _veri_klasoru:
        return _veri_klasoru
    aday = _arguman_klasoru()
    if aday:
        os.makedirs(aday, exist_ok=True)
        _veri_klasoru = aday
    elif _yazilabilir(program_klasoru()):
        _veri_klasoru = program_klasoru()
    else:
        _veri_klasoru = yedek_klasoru_alternatif()
        os.makedirs(_veri_klasoru, exist_ok=True)
    return _veri_klasoru


def yol(*parcalar):
    return os.path.join(veri_klasoru(), *parcalar)


def yedek_kok():
    return yol(YEDEK_KOK)


def config_yolu():
    return yol(YAPILANDIRMA)


def sifre_dosyasi():
    return yol(SIFRE_DOSYASI)


def kuyruk_klasoru():
    return yol(KUYRUK)


def log_dosyasi():
    return yol(LOG_DOSYASI)
