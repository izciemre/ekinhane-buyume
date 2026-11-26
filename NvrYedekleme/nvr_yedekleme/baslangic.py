"""Windows açılınca programı sistem tepsisinde başlatma (HKCU\\...\\Run kaydı).

Kurulumdaki "Windows açılınca başlat" seçeneği de aynı kaydı yazar; Ayarlar sayfasındaki
kutu bu kaydın varlığını gösterir/değiştirir.
"""

import logging
import sys

log = logging.getLogger("nvr_yedek")

ANAHTAR = r"Software\Microsoft\Windows\CurrentVersion\Run"
DEGER_ADI = "TISE NVR Yedekleme"
TEPSI_ARGUMANI = "--tepside"


def destekleniyor():
    """Yalnızca Windows'ta ve derlenmiş (.exe) sürümde anlamlıdır."""
    return sys.platform == "win32" and getattr(sys, "frozen", False)


def _komut():
    return '"%s" %s' % (sys.executable, TEPSI_ARGUMANI)


def acik_mi():
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ANAHTAR) as k:
            deger, _ = winreg.QueryValueEx(k, DEGER_ADI)
            return bool(deger)
    except OSError:
        return False


def ayarla(acik):
    """Kaydı ekler/siler. Başarılıysa True."""
    if not destekleniyor():
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ANAHTAR, 0, winreg.KEY_SET_VALUE) as k:
            if acik:
                winreg.SetValueEx(k, DEGER_ADI, 0, winreg.REG_SZ, _komut())
            else:
                try:
                    winreg.DeleteValue(k, DEGER_ADI)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        log.exception("Baslangic kaydi degistirilemedi")
        return False
