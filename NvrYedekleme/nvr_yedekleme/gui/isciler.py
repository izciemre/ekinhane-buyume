"""Arka plan işleri (arayüz donmasın diye ayrı iş parçacığında)."""

import logging
import threading

from PySide6.QtCore import QObject, QThread, Signal

from .. import kesif, yedekleme

log = logging.getLogger("nvr_yedek")


class _Isci(QObject):
    bitti = Signal(object)
    hata = Signal(str)

    def __init__(self):
        super().__init__()
        self.iptal = threading.Event()

    def calis(self):  # alt sınıflar doldurur
        raise NotImplementedError

    def _calistir(self):
        try:
            self.bitti.emit(self.calis())
        except Exception as h:  # noqa: BLE001
            log.exception("Arka plan işi hata verdi")
            self.hata.emit("%s: %s" % (type(h).__name__, h))


def baslat(sahip, isci):
    """İşçiyi yeni QThread'de başlatır; referansları sahip üzerinde tutar."""
    is_parcacigi = QThread(sahip)
    isci.moveToThread(is_parcacigi)
    is_parcacigi.started.connect(isci._calistir)
    isci.bitti.connect(is_parcacigi.quit)
    isci.hata.connect(is_parcacigi.quit)
    is_parcacigi.finished.connect(is_parcacigi.deleteLater)
    liste = sahip.__dict__.setdefault("_isciler", [])
    liste.append((is_parcacigi, isci))
    is_parcacigi.finished.connect(lambda: liste.remove((is_parcacigi, isci))
                                  if (is_parcacigi, isci) in liste else None)
    is_parcacigi.start()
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
    mail_durumu = Signal(str, str)

    def __init__(self, firma, secimler, mail_gonder, kamera_sifreleri):
        super().__init__()
        self.firma, self.secimler = firma, secimler
        self.mail_gonder, self.kamera_sifreleri = mail_gonder, kamera_sifreleri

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
        if self.mail_gonder and sonuclar:
            self.mail_durumu.emit("gonderiliyor", "")
            durum, ayrinti = yedekleme.sonuc_maili_gonder(self.firma, sonuclar)
            self.mail_durumu.emit(durum, ayrinti)
        return sonuclar


class MailIscisi(_Isci):
    def __init__(self, fonk, *argumanlar):
        super().__init__()
        self.fonk, self.argumanlar = fonk, argumanlar

    def calis(self):
        return self.fonk(*self.argumanlar)


class FonksiyonIscisi(MailIscisi):
    """Herhangi bir fonksiyonu arka planda çalıştırır."""
