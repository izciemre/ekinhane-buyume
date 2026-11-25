"""NVR Yedekleme — masaüstü uygulaması giriş noktası.

  NVR_Yedekleme.exe                 → arayüz
  NVR_Yedekleme.exe --otomatik      → arayüzsüz aylık yedek (zamanlanmış görev çalıştırır)
"""

import logging
import sys


def main():
    from nvr_yedekleme import yedekleme
    yedekleme.loglama_kur()
    if "--otomatik" in sys.argv:
        try:
            yedekleme.otomatik_calis()
        except Exception:  # noqa: BLE001
            logging.exception("Otomatik çalışma beklenmeyen hata")
            return 1
        return 0
    from nvr_yedekleme.gui.ana_pencere import calistir
    return calistir()


if __name__ == "__main__":
    sys.exit(main())
