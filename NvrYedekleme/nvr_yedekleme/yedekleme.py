"""Yedekleme akışı: cihazdan çek → ham dosyalar + Excel + CSV → zip.

Arayüzden bağımsızdır; GUI de, zamanlanmış görev (--otomatik) de bunu kullanır.
"""

import csv
import datetime as dt
import json
import logging
import os
import re
import sys
import traceback
import zipfile

import requests

from . import guvenli_depo, yollar, zamanlayici
from .kesif import Cihaz
from .rapor import rapor_yaz
from .toplayicilar import DahuaToplayici, HikToplayici, dahua_ayristir, dahua_csv_yaz, hik_ayristir

log = logging.getLogger("nvr_yedek")

# --------------------------------------------------------------------------- yardımcılar

def dosya_adi_temizle(ad):
    return re.sub(r'[\\/:*?"<>|]+', "_", str(ad)).strip() or "cihaz"


def config_oku():
    return guvenli_depo.yapilandirma_oku(yollar.config_yolu())


def config_yaz(veri):
    guvenli_depo.yapilandirma_yaz(yollar.config_yolu(), veri)


def kamera_sifreleri_yukle():
    """kamera_sifreleri.json → {"varsayilan": "...", "192.168.1.10": "..."}"""
    yol = yollar.sifre_dosyasi()
    if not os.path.exists(yol):
        return {}
    try:
        with open(yol, encoding="utf-8-sig") as dosya:
            veri = json.load(dosya)
        return veri if isinstance(veri, dict) else {}
    except (ValueError, OSError) as hata:
        log.warning("%s okunamadı (%s)", yollar.SIFRE_DOSYASI, hata)
        return {}


def kamera_sifreleri_kaydet(sifreler):
    guvenli_depo.yapilandirma_yaz(yollar.sifre_dosyasi(), sifreler)


def klasoru_ziple(klasor, zip_yolu):
    hedef = os.path.abspath(zip_yolu)
    with zipfile.ZipFile(zip_yolu, "w", zipfile.ZIP_DEFLATED) as z:
        for kok, _, dosyalar in os.walk(klasor):
            for d in dosyalar:
                tam = os.path.join(kok, d)
                if os.path.abspath(tam) == hedef:  # zip kendini içine yazmasın
                    continue
                z.write(tam, os.path.relpath(tam, os.path.dirname(klasor)))
    return zip_yolu


# --------------------------------------------------------------------------- tek cihaz

def bir_cihazi_yedekle(cihaz, kadi, sifre, firma="", kamera_sifreleri=None, ilerleme=None):
    """Bir cihazı yedekler. ilerleme(metin, yuzde) ile durum bildirir. Sonuç sözlüğü döner."""
    def bildir(metin, yuzde=None):
        log.info("%s: %s", cihaz.ip, metin)
        if ilerleme:
            ilerleme(metin, yuzde)

    sonuc = {"basari": False, "ip": cihaz.ip, "marka": cihaz.marka, "ad": cihaz.ad or cihaz.model,
             "firma": firma, "klasor": "", "rapor": "", "csv": "", "zip": "", "eksik": [],
             "ozet": {}, "hata": ""}
    zaman = dt.datetime.now()
    damga = zaman.strftime("%Y%m%d%H%M%S")
    kok = yollar.yedek_kok()
    if firma:
        kok = os.path.join(kok, dosya_adi_temizle(firma))
    klasor = os.path.join(kok, "%s_%s" % (zaman.strftime("%Y-%m-%d_%H%M"), cihaz.ip))
    ham_klasor = os.path.join(klasor, "ham")
    try:
        os.makedirs(ham_klasor, exist_ok=True)
        if cihaz.marka == "Dahua":
            toplayici, ayristir = DahuaToplayici(cihaz.ip, cihaz.http_port, kadi, sifre), dahua_ayristir
        else:
            toplayici, ayristir = HikToplayici(cihaz.ip, cihaz.http_port, kadi, sifre), hik_ayristir

        bildir("Cihaza bağlanılıyor...", 2)
        ham, eksik = toplayici.ham_cek(
            lambda sira, toplam, ad: bildir("Alınıyor: %s" % ad, int(5 + 70 * sira / toplam)))
        if not ham:
            raise requests.RequestException(
                "cihazdan hiçbir bilgi alınamadı (IP/port doğru mu, cihaz erişilebilir mi?)")

        bildir("Ham veriler kaydediliyor...", 78)
        for ad, metin in ham.items():
            uzanti = ".xml" if metin.lstrip().startswith("<") else ".txt"
            with open(os.path.join(ham_klasor, ad + uzanti), "w", encoding="utf-8") as dosya:
                dosya.write(metin)

        bildir("Veriler ayrıştırılıyor...", 82)
        veri = ayristir(ham)
        model = dosya_adi_temizle(dict(veri.get("sistem", [])).get("Model", "") or cihaz.model
                                  or cihaz.marka)

        bildir("Excel raporu oluşturuluyor...", 86)
        rapor_yolu = os.path.join(klasor, "Rapor_%s_%s_%s.xlsx" % (model, cihaz.ip, damga))
        rapor_yaz(rapor_yolu, cihaz, veri, eksik, giris={"kullanici": kadi, "sifre": sifre})

        csv_yolu = ""
        if veri.get("kameralar"):
            bildir("Kamera listesi (CSV) yazılıyor...", 90)
            if cihaz.marka == "Dahua":
                csv_yolu = os.path.join(klasor, "RemoteConfig_%s.csv" % damga)
                dahua_csv_yaz(csv_yolu, veri["kameralar"], kamera_sifreleri)
            else:
                csv_yolu = os.path.join(klasor, "Kameralar_%s_%s.csv" % (cihaz.ip, damga))
                with open(csv_yolu, "w", newline="", encoding="utf-8-sig") as dosya:
                    yazici = csv.writer(dosya)
                    anahtarlar = list(veri["kameralar"][0].keys())
                    yazici.writerow(anahtarlar)
                    for k in veri["kameralar"]:
                        yazici.writerow([k.get(a, "") for a in anahtarlar])

        bildir("Zip arşivi oluşturuluyor...", 95)
        zip_yolu = os.path.join(klasor, "Yedek_%s_%s.zip" % (model, damga))
        klasoru_ziple(klasor, zip_yolu)

        sonuc.update({
            "basari": True, "klasor": klasor, "rapor": rapor_yolu, "csv": csv_yolu,
            "zip": zip_yolu, "eksik": eksik,
            "ozet": {"model": dict(veri.get("sistem", [])).get("Model", "") or cihaz.model,
                     "kamera": len(veri.get("kameralar", [])),
                     "disk": len(veri.get("diskler", [])),
                     "bagli": sum(1 for k in veri.get("kameralar", [])
                                  if k.get("Bağlantı Durumu") == "Bağlı")},
            "veri": veri,
        })
        bildir("Yedek tamamlandı", 100)
    except PermissionError:
        sonuc["hata"] = "Kullanıcı adı veya şifre hatalı"
    except requests.exceptions.ConnectTimeout:
        sonuc["hata"] = "Cihaza bağlanılamadı (zaman aşımı) — IP/port doğru mu?"
    except requests.exceptions.ConnectionError:
        sonuc["hata"] = "Cihaza bağlanılamadı — IP/port doğru mu, cihaz açık mı?"
    except requests.RequestException as hata:
        sonuc["hata"] = str(hata)
        log.warning("Yedekleme hatasi %s: %s", cihaz.ip, hata)
    except Exception as hata:  # noqa: BLE001
        izx = traceback.extract_tb(sys.exc_info()[2])
        nokta = izx[-1] if izx else None
        sonuc["hata"] = "%s: %s" % (type(hata).__name__, hata)
        if nokta:
            sonuc["hata"] += "  (%s:%d)" % (os.path.basename(nokta.filename), nokta.lineno)
        log.exception("Beklenmeyen hata: %s", cihaz.ip)
    if sonuc["hata"]:
        log.warning("%s yedeklenemedi: %s", cihaz.ip, sonuc["hata"])
        for temizle in (ham_klasor, klasor):  # boş kalan klasörleri bırakma
            try:
                os.rmdir(temizle)
            except OSError:
                pass
    return sonuc


# --------------------------------------------------------------------------- otomatik

def gorev_hedefi():
    """Zamanlanmış görevin çalıştıracağı exe (yalnızca derlenmiş sürümde)."""
    return sys.executable if getattr(sys, "frozen", False) else None


def otomatik_ayar():
    return config_oku().get("otomatik") or {}


def otomatik_kaydet(firma, secimler, gun, saat):
    """secimler: [(Cihaz, kadi, sifre), ...] — şifreler DPAPI ile saklanır."""
    cihazlar = [{"marka": c.marka, "ip": c.ip, "http_port": c.http_port, "ad": c.ad or c.model,
                 "model": c.model, "kullanici": kadi, "sifre": guvenli_depo.gizle(sifre)}
                for c, kadi, sifre in secimler]
    config = config_oku()
    config["otomatik"] = {"firma": firma, "gun": int(gun), "saat": saat, "cihazlar": cihazlar}
    config_yaz(config)


def otomatik_cihaz_ekle(firma, secimler):
    """Mevcut otomatik listeye cihaz ekler/günceller (gün/saat korunur)."""
    oto = otomatik_ayar()
    mevcut = {c["ip"]: c for c in oto.get("cihazlar", [])}
    for c, kadi, sifre in secimler:
        mevcut[c.ip] = {"marka": c.marka, "ip": c.ip, "http_port": c.http_port,
                        "ad": c.ad or c.model, "model": c.model, "kullanici": kadi,
                        "sifre": guvenli_depo.gizle(sifre)}
    config = config_oku()
    config["otomatik"] = {"firma": firma or oto.get("firma", ""), "gun": oto.get("gun", 1),
                          "saat": oto.get("saat", "09:00"), "cihazlar": list(mevcut.values())}
    config_yaz(config)


def otomatik_zaman_kaydet(firma, gun, saat, cihaz_ipleri=None):
    config = config_oku()
    oto = config.get("otomatik") or {"cihazlar": []}
    oto.update({"firma": firma, "gun": int(gun), "saat": saat})
    if cihaz_ipleri is not None:
        oto["cihazlar"] = [c for c in oto.get("cihazlar", []) if c["ip"] in cihaz_ipleri]
    config["otomatik"] = oto
    config_yaz(config)


def otomatik_calis(ilerleme=None):
    """Kayıtlı cihazları yedekler (zamanlanmış görev bunu çağırır)."""
    log.info("Otomatik yedekleme başladı")
    oto = otomatik_ayar()
    firma = oto.get("firma", "")
    if not oto.get("cihazlar"):
        log.warning("Otomatik yedek çalıştı ama kayıtlı cihaz yok")
        return []

    sonuclar = []
    kamera_sifreleri = kamera_sifreleri_yukle()
    for c in oto["cihazlar"]:
        cihaz = Cihaz(c["marka"], c["ip"], model=c.get("model", ""), ad=c.get("ad", ""),
                      http_port=c.get("http_port", 80))
        try:
            sifre = guvenli_depo.ac(c["sifre"])
        except Exception as hata:  # noqa: BLE001
            log.error("Şifre çözülemedi %s: %s", c["ip"], hata)
            sonuclar.append({"basari": False, "ip": c["ip"], "marka": c["marka"],
                             "ad": c.get("ad", ""), "hata": "saklı şifre çözülemedi",
                             "eksik": [], "ozet": {}, "zip": ""})
            continue
        sonuclar.append(bir_cihazi_yedekle(
            cihaz, c.get("kullanici", "admin"), sifre, firma, kamera_sifreleri,
            (lambda m, y, ip=c["ip"]: ilerleme("%s — %s" % (ip, m), y)) if ilerleme else None))
    basarili = sum(1 for s in sonuclar if s["basari"])
    log.info("Otomatik yedekleme bitti: %d/%d cihaz başarılı", basarili, len(sonuclar))
    return sonuclar


# --------------------------------------------------------------------------- ortam / geçmiş

def ortam_kontrol():
    """[(durum, metin)] — durum: 'ok' | 'uyari' | 'hata'"""
    sonuc = []
    try:
        os.makedirs(yollar.yedek_kok(), exist_ok=True)
        deneme = yollar.yol(".yazma_denemesi")
        with open(deneme, "w") as d:
            d.write("x")
        os.remove(deneme)
        sonuc.append(("ok", "Yedek klasörüne yazılabiliyor: %s" % yollar.veri_klasoru()))
    except OSError as hata:
        sonuc.append(("hata", "Veri klasörüne yazılamıyor (%s)" % hata))
    if sys.platform == "win32":
        if zamanlayici.yonetici_mi():
            sonuc.append(("ok", "Yönetici yetkisi var (aylık görev kurulabilir)"))
        else:
            sonuc.append(("uyari", "Yönetici yetkisi yok (aylık görev kurmak için gerekir)"))
    return sonuc


def yedek_gecmisi():
    """Yedek klasörlerini tarar → en yeni önce [{tarih, ip, firma, klasor, rapor, zip, boyut}]"""
    kok = yollar.yedek_kok()
    kayitlar = []
    if not os.path.isdir(kok):
        return kayitlar
    desen = re.compile(r"^(\d{4}-\d{2}-\d{2})_(\d{4})_(\d+\.\d+\.\d+\.\d+)$")
    for klasor, alt, dosyalar in os.walk(kok):
        e = desen.match(os.path.basename(klasor))
        if not e:
            continue
        alt[:] = []
        try:
            tarih = dt.datetime.strptime(e.group(1) + e.group(2), "%Y-%m-%d%H%M")
        except ValueError:
            continue
        rapor = next((os.path.join(klasor, d) for d in dosyalar if d.endswith(".xlsx")), "")
        zip_ = next((os.path.join(klasor, d) for d in dosyalar if d.endswith(".zip")), "")
        goreli = os.path.relpath(os.path.dirname(klasor), kok)
        kayitlar.append({
            "tarih": tarih, "ip": e.group(3), "firma": "" if goreli == "." else goreli,
            "klasor": klasor, "rapor": rapor, "zip": zip_,
            "model": (os.path.basename(rapor)[6:].split("_" + e.group(3))[0] if rapor else ""),
            "boyut": os.path.getsize(zip_) if zip_ else 0,
        })
    kayitlar.sort(key=lambda k: k["tarih"], reverse=True)
    return kayitlar


def loglama_kur():
    logging.basicConfig(filename=yollar.log_dosyasi(), level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s  %(levelname)s  %(message)s")
