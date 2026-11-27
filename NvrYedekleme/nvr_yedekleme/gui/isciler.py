"""Arka plan işleri (arayüz donmasın diye ayrı iş parçacığında).

ÖNEMLİ: İş ayrı bir iş parçacığında çalışır; sonuç (bitti/hata) ise ANA iş parçacığında
yeniden yayınlanır. Böylece bu sinyallere bağlı slotlar — düz lambda olsalar bile — ana
iş parçacığında çalışır ve içlerinden pencere/mesaj kutusu açmak programı çökertmez.
(PySide'da QObject olmayan bir slot, sinyal worker'dan yayınlanırsa worker'da çalışırdı.)
"""

import logging
import threading

from PySide6.QtCore import QObject, Signal

from .. import kesif, yedekleme

log = logging.getLogger("nvr_yedek")


class _Isci(QObject):
    # Dışarıya açık sinyaller — her zaman ANA iş parçacığında yayınlanır
    bitti = Signal(object)
    hata = Signal(str)
    # İç sinyaller — worker iş parçacığından yayınlanır, ana iş parçacığına taşınır
    _ic_bitti = Signal(object)
    _ic_hata = Signal(str)

    def __init__(self):
        super().__init__()
        self.iptal = threading.Event()
        # isci ana iş parçacığında yaşar; iç sinyal worker'dan gelince bağlantı "queued"
        # olur ve açık sinyal ana iş parçacığında yeniden yayınlanır.
        self._ic_bitti.connect(self.bitti)
        self._ic_hata.connect(self.hata)

    def calis(self):  # alt sınıflar doldurur
        raise NotImplementedError

    def _calistir(self):
        try:
            self._ic_bitti.emit(self.calis())
        except Exception as h:  # noqa: BLE001
            log.exception("Arka plan işi hata verdi")
            self._ic_hata.emit("%s: %s" % (type(h).__name__, h))


def baslat(sahip, isci):
    """İşçiyi ayrı bir iş parçacığında çalıştırır; sonuç ana iş parçacığında yayınlanır.

    isci ANA iş parçacığında kalır (moveToThread yok); yalnızca calis() ayrı iş
    parçacığında döner. Referanslar iş bitene kadar `sahip` üzerinde tutulur.
    """
    liste = sahip.__dict__.setdefault("_isciler", [])
    kayit = [isci, None]

    def temizle(*_):
        if kayit in liste:
            liste.remove(kayit)

    # Temizlik, ana iş parçacığında yayınlanan açık sinyallere bağlanır (güvenli).
    isci.bitti.connect(temizle)
    isci.hata.connect(temizle)

    t = threading.Thread(target=isci._calistir, name="nvr-isci", daemon=True)
    kayit[1] = t
    liste.append(kayit)
    t.start()
    return isci


class TaramaIscisi(_Isci):
    def calis(self):
        return kesif.agi_tara(kesif.TARAMA_SURESI, self.iptal)


class MarkaIscisi(_Isci):
    def __init__(self, ip, port):
        super().__init__()
        self.ip, self.port = ip, port

    def calis(self):
        return kesif.marka_tespit(self.ip, self.port)


class YedeklemeIscisi(_Isci):
    """secimler: [(Cihaz, kadi, sifre)]"""
    cihaz_basladi = Signal(int)
    cihaz_ilerleme = Signal(int, str, int)
    cihaz_bitti = Signal(int, object)

    def __init__(self, firma, secimler, kamera_sifreleri):
        super().__init__()
        self.firma, self.secimler, self.kamera_sifreleri = firma, secimler, kamera_sifreleri

    def calis(self):
        sonuclar = []
        for i, (cihaz, kadi, sifre) in enumerate(self.secimler):
            if self.iptal.is_set():
                break
            self.cihaz_basladi.emit(i)
            sonuc = yedekleme.bir_cihazi_yedekle(
                cihaz, kadi, sifre, self.firma, self.kamera_sifreleri,
                lambda m, y, i=i: self.cihaz_ilerleme.emit(i, m, -1 if y is None else y))
            sonuclar.append(sonuc)
            self.cihaz_bitti.emit(i, sonuc)
        return sonuclar


class FonksiyonIscisi(_Isci):
    """Herhangi bir fonksiyonu arka planda çalıştırır."""

    def __init__(self, fonk, *argumanlar):
        super().__init__()
        self.fonk, self.argumanlar = fonk, argumanlar

    def calis(self):
        return self.fonk(*self.argumanlar)
