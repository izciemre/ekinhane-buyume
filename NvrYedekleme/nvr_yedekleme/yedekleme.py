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

from . import analiz, guvenli_depo, yollar, zamanlayici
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


def _kimlik_anahtari(cihaz):
    """Cihazı tanımak için sabit anahtar: MAC varsa MAC, yoksa IP."""
    return ("mac:" + cihaz.mac.lower()) if getattr(cihaz, "mac", "") else ("ip:" + cihaz.ip)


def cihaz_kimligi_kaydet(cihaz, kadi, sifre):
    """Bir cihazın kullanıcı adı/şifresini bu bilgisayara özel şifreleyerek saklar."""
    if not sifre:
        return
    config = config_oku()
    defter = config.get("kimlikler")
    if not isinstance(defter, dict):
        defter = {}
    defter[_kimlik_anahtari(cihaz)] = {
        "ip": cihaz.ip, "mac": getattr(cihaz, "mac", ""), "kullanici": kadi or "admin",
        "sifre": guvenli_depo.gizle(sifre)}
    config["kimlikler"] = defter
    config_yaz(config)


def cihaz_kimligi_al(cihaz):
    """Kayıtlı kullanıcı adı/şifreyi döndürür → (kadi, sifre) veya (None, None)."""
    defter = config_oku().get("kimlikler")
    if not isinstance(defter, dict):
        return None, None
    kayit = defter.get(_kimlik_anahtari(cihaz))
    if not kayit and getattr(cihaz, "mac", ""):
        kayit = next((v for v in defter.values() if v.get("ip") == cihaz.ip), None)
    if not kayit:
        return None, None
    try:
        return kayit.get("kullanici", "admin"), guvenli_depo.ac(kayit.get("sifre", ""))
    except OSError:
        return kayit.get("kullanici", "admin"), None


def cihaz_kimligi_sil(cihaz):
    config = config_oku()
    defter = config.get("kimlikler")
    if isinstance(defter, dict) and defter.pop(_kimlik_anahtari(cihaz), None) is not None:
        config["kimlikler"] = defter
        config_yaz(config)


def kimlik_dogrula(cihaz, kadi, sifre):
    """Cihaza bağlanıp kullanıcı adı/şifreyi doğrular → (basari, mesaj)."""
    yol = ("/cgi-bin/magicBox.cgi?action=getSystemInfo" if cihaz.marka == "Dahua"
           else "/ISAPI/System/deviceInfo")
    try:
        r = requests.get("http://%s:%s%s" % (cihaz.ip, cihaz.http_port, yol),
                         auth=requests.auth.HTTPDigestAuth(kadi, sifre), timeout=8)
        if r.status_code == 401:
            return False, "Kullanıcı adı veya şifre hatalı"
        if r.status_code == 200:
            return True, "Bağlantı başarılı"
        return False, "Cihaz beklenmedik yanıt verdi (HTTP %s)" % r.status_code
    except requests.RequestException as hata:
        return False, "Cihaza bağlanılamadı (%s)" % type(hata).__name__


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
        if cihaz.marka in ("Dahua", "Neutron", "Amcrest"):
            # Neutron/Amcrest = Dahua OEM; aynı CGI API
            toplayici, ayristir = DahuaToplayici(cihaz.ip, cihaz.http_port, kadi, sifre), dahua_ayristir
        elif cihaz.marka == "Hikvision":
            toplayici, ayristir = HikToplayici(cihaz.ip, cihaz.http_port, kadi, sifre), hik_ayristir
        elif cihaz.marka == "Xiongmai":
            # Xiongmai / XMEye / Sofia — ONVIF'siz ucuz DVR/NVR (DVRIP, port 34567)
            from . import xm
            toplayici = xm.XMIstemci(cihaz.ip, getattr(cihaz, "dvrip_port", xm.DVRIP_PORT),
                                     kadi, sifre)
            ayristir = xm.xm_ayristir
        else:
            # Milesight ve diğer ONVIF uyumlu cihazlar
            from . import onvif
            toplayici = onvif.OnvifIstemci(cihaz.ip, cihaz.http_port, kadi, sifre,
                                           getattr(cihaz, "xaddr", ""))
            ayristir = onvif.onvif_ayristir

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

        # Ayrıştırılmış veri: sonradan karşılaştırma / PDF için
        with open(os.path.join(klasor, "veri.json"), "w", encoding="utf-8") as dosya:
            json.dump(veri, dosya, ensure_ascii=False, indent=2)

        bildir("Excel raporu oluşturuluyor...", 85)
        rapor_yolu = os.path.join(klasor, "Rapor_%s_%s_%s.xlsx" % (model, cihaz.ip, damga))
        rapor_yaz(rapor_yolu, cihaz, veri, eksik, giris={"kullanici": kadi, "sifre": sifre})

        pdf_yolu = ""
        try:
            bildir("PDF raporu oluşturuluyor...", 88)
            from . import pdf_rapor
            pdf_yolu = os.path.join(klasor, "Rapor_%s_%s_%s.pdf" % (model, cihaz.ip, damga))
            pdf_rapor.pdf_yaz(pdf_yolu, cihaz, veri, firma,
                              giris={"kullanici": kadi, "sifre": sifre})
        except Exception:  # noqa: BLE001 — PDF isteğe bağlı, Excel zaten var
            log.exception("PDF raporu oluşturulamadı: %s", cihaz.ip)
            pdf_yolu = ""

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

        en_kotu, uyarilar = analiz.saglik_ozeti(veri)
        sonuc.update({
            "basari": True, "klasor": klasor, "rapor": rapor_yolu, "pdf": pdf_yolu,
            "csv": csv_yolu, "zip": zip_yolu, "eksik": eksik,
            "saglik": en_kotu, "uyarilar": uyarilar,
            "ozet": {"model": dict(veri.get("sistem", [])).get("Model", "") or cihaz.model,
                     "kamera": len(veri.get("kameralar", [])),
                     "disk": len(veri.get("diskler", [])),
                     "bagli": sum(1 for k in veri.get("kameralar", [])
                                  if k.get("Bağlantı Durumu") == "Bağlı")},
            "veri": veri,
        })
        eski_yedekleri_temizle(os.path.dirname(klasor), cihaz.ip)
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
    son_otomatik_yaz(firma, sonuclar)
    try:
        from . import mail_gonder
        durum = mail_gonder.yedek_sonucunu_bildir(firma, sonuclar, otomatik=True)
        log.info("Mail bildirimi: %s", durum)
    except Exception:  # noqa: BLE001 — mail hatası yedeği bozmasın
        log.exception("Mail bildirimi gönderilemedi")
    return sonuclar


def son_otomatik_yaz(firma, sonuclar):
    """Sistem tepsisindeki programın bildirim gösterebilmesi için son otomatik yedek özeti.

    Zamanlanmış görev SYSTEM olarak çalıştığından kullanıcıya kendisi bildirim gösteremez;
    tepsideki program bu dosyayı izler.
    """
    ozet = {"zaman": dt.datetime.now().isoformat(timespec="seconds"), "firma": firma,
            "toplam": len(sonuclar), "basarili": sum(1 for s in sonuclar if s["basari"]),
            "hatalar": ["%s: %s" % (s.get("ip", "?"), s.get("hata", "")) for s in sonuclar
                        if not s["basari"]][:10]}
    try:
        with open(yollar.yol("son_otomatik.json"), "w", encoding="utf-8") as dosya:
            json.dump(ozet, dosya, ensure_ascii=False, indent=2)
    except OSError:
        log.warning("son_otomatik.json yazılamadı", exc_info=True)


def son_otomatik_oku():
    try:
        with open(yollar.yol("son_otomatik.json"), encoding="utf-8") as dosya:
            return json.load(dosya)
    except (OSError, ValueError):
        return None


def tepsi_ayari():
    """{"kapatinca_tepside": bool, "bilgi_gosterildi": bool}"""
    ayar = {"kapatinca_tepside": True, "bilgi_gosterildi": False}
    ayar.update(config_oku().get("tepsi") or {})
    return ayar


def tepsi_kaydet(**degerler):
    config = config_oku()
    ayar = config.get("tepsi") or {}
    ayar.update(degerler)
    config["tepsi"] = ayar
    config_yaz(config)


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
        pdf = next((os.path.join(klasor, d) for d in dosyalar if d.endswith(".pdf")), "")
        zip_ = next((os.path.join(klasor, d) for d in dosyalar if d.endswith(".zip")), "")
        veri_yolu = os.path.join(klasor, "veri.json") if "veri.json" in dosyalar else ""
        goreli = os.path.relpath(os.path.dirname(klasor), kok)
        kayitlar.append({
            "tarih": tarih, "ip": e.group(3), "firma": "" if goreli == "." else goreli,
            "klasor": klasor, "rapor": rapor, "pdf": pdf, "zip": zip_, "veri_yolu": veri_yolu,
            "model": (os.path.basename(rapor)[6:].split("_" + e.group(3))[0] if rapor else ""),
            "boyut": os.path.getsize(zip_) if zip_ else 0,
        })
    kayitlar.sort(key=lambda k: k["tarih"], reverse=True)
    return kayitlar


def veri_oku(kayit):
    """Bir geçmiş kaydının ayrıştırılmış verisini (veri.json) okur; yoksa None."""
    yol = kayit.get("veri_yolu") or os.path.join(kayit.get("klasor", ""), "veri.json")
    if not yol or not os.path.exists(yol):
        return None
    try:
        with open(yol, encoding="utf-8") as dosya:
            return json.load(dosya)
    except (ValueError, OSError):
        return None


def cihaz_gecmisi(ip):
    """Bir IP'nin yedeklerini en yeni önce döndürür."""
    return [k for k in yedek_gecmisi() if k["ip"] == ip]


# ----- otomatik temizlik (saklama politikası) ------------------------------

VARSAYILAN_SAKLAMA = {"adet": 0, "gun": 0}  # 0 = sınırsız (temizleme kapalı)


def saklama_ayari():
    ayar = dict(VARSAYILAN_SAKLAMA)
    kayit = config_oku().get("saklama")
    if isinstance(kayit, dict):
        ayar.update({k: int(kayit.get(k, 0) or 0) for k in ("adet", "gun")})
    return ayar


def saklama_kaydet(adet, gun):
    config = config_oku()
    config["saklama"] = {"adet": int(adet or 0), "gun": int(gun or 0)}
    config_yaz(config)


def eski_yedekleri_temizle(firma_klasoru, ip):
    """Saklama ayarına göre bir cihazın eski yedek klasörlerini siler. Silinen klasör sayısı."""
    import shutil

    ayar = saklama_ayari()
    adet, gun = ayar["adet"], ayar["gun"]
    if adet <= 0 and gun <= 0:
        return 0
    desen = re.compile(r"^(\d{4}-\d{2}-\d{2})_(\d{4})_" + re.escape(ip) + r"$")
    klasorler = []
    try:
        for ad in os.listdir(firma_klasoru):
            e = desen.match(ad)
            tam = os.path.join(firma_klasoru, ad)
            if e and os.path.isdir(tam):
                try:
                    tarih = dt.datetime.strptime(e.group(1) + e.group(2), "%Y-%m-%d%H%M")
                    klasorler.append((tarih, tam))
                except ValueError:
                    pass
    except OSError:
        return 0
    klasorler.sort(reverse=True)  # en yeni önce
    silinecek = set()
    if adet > 0:
        for _, yol in klasorler[adet:]:
            silinecek.add(yol)
    if gun > 0:
        sinir = dt.datetime.now() - dt.timedelta(days=gun)
        for tarih, yol in klasorler:
            if tarih < sinir:
                silinecek.add(yol)
    silinen = 0
    for yol in silinecek:
        try:
            shutil.rmtree(yol)
            silinen += 1
        except OSError:
            log.warning("Eski yedek silinemedi: %s", yol)
    if silinen:
        log.info("%d eski yedek silindi (%s)", silinen, ip)
    return silinen


# ----- çok lokasyonlu özet -------------------------------------------------

def lokasyon_ozeti():
    """Firma/lokasyon bazında özet: [{firma, cihaz_sayisi, yedek_sayisi, son_yedek, gun_once}]"""
    gecmis = yedek_gecmisi()
    gruplar = {}
    for k in gecmis:
        firma = k["firma"] or "(firmasız)"
        g = gruplar.setdefault(firma, {"firma": firma, "ipler": set(), "yedek_sayisi": 0,
                                       "son_yedek": None})
        g["ipler"].add(k["ip"])
        g["yedek_sayisi"] += 1
        if g["son_yedek"] is None or k["tarih"] > g["son_yedek"]:
            g["son_yedek"] = k["tarih"]
    simdi = dt.datetime.now()
    sonuc = []
    for g in gruplar.values():
        gun_once = (simdi - g["son_yedek"]).days if g["son_yedek"] else None
        sonuc.append({"firma": g["firma"], "cihaz_sayisi": len(g["ipler"]),
                      "yedek_sayisi": g["yedek_sayisi"], "son_yedek": g["son_yedek"],
                      "gun_once": gun_once})
    sonuc.sort(key=lambda s: (s["gun_once"] is None, -(s["gun_once"] or 0)), reverse=True)
    return sonuc


def loglama_kur():
    logging.basicConfig(filename=yollar.log_dosyasi(), level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s  %(levelname)s  %(message)s")
