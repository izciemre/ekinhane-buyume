"""Yedek verisi üzerinde analizler: sağlık kontrolü ve iki yedek karşılaştırması.

Cihazdan zaten çekilen veriyle çalışır; yeni bir ağ erişimi gerektirmez.
"""

import re

# --------------------------------------------------------------------------- yardımcı

def _gb(metin):
    """'3.64 TB' / '500.00 GB' metnini GB değerine çevirir (karşılaştırma için)."""
    if not metin:
        return 0.0
    e = re.search(r"([\d.,]+)\s*(TB|GB|MB)", str(metin), re.I)
    if not e:
        return 0.0
    sayi = float(e.group(1).replace(",", "."))
    birim = e.group(2).upper()
    return sayi * 1024 if birim == "TB" else (sayi / 1024 if birim == "MB" else sayi)


def _kamera_anahtari(k):
    """Kamerayı yedekler arası eşleştirmek için sabit kimlik (kanal > IP)."""
    return "kanal:%s" % k.get("Kanal") if k.get("Kanal") not in (None, "") else "ip:%s" % k.get("IP Adresi", "")


# --------------------------------------------------------------------------- sağlık kontrolü

def saglik_kontrol(veri):
    """Yedek verisinden uyarı listesi üretir → [(önem, metin)].

    önem: 'hata' (kırmızı) | 'uyari' (sarı) | 'bilgi' (yeşil/nötr)
    """
    uyarilar = []
    kameralar = veri.get("kameralar", [])

    # Bağlı olmayan kameralar
    if kameralar and any(k.get("Bağlantı Durumu") for k in kameralar):
        kopuk = [k for k in kameralar
                 if k.get("Bağlantı Durumu") and k.get("Bağlantı Durumu") != "Bağlı"]
        if kopuk:
            adlar = ", ".join("%s (%s)" % (k.get("Kamera Adı") or ("Kanal " + str(k.get("Kanal"))),
                                           k.get("IP Adresi", "")) for k in kopuk[:6])
            if len(kopuk) > 6:
                adlar += " ve %d diğer" % (len(kopuk) - 6)
            uyarilar.append(("uyari", "%d kamera bağlı değil: %s" % (len(kopuk), adlar)))

    # Diskler: arıza ve doluluk
    for d in veri.get("diskler", []):
        saglik = str(d.get("Sağlık Durumu", "")).lower()
        ad = d.get("Disk Adı") or ("Disk " + str(d.get("No", "")))
        if saglik and saglik not in ("normal", "ok", "good", "success"):
            uyarilar.append(("hata", "Disk arızalı olabilir: %s — durum: %s"
                             % (ad, d.get("Sağlık Durumu"))))
        toplam = _gb(d.get("Toplam Alan"))
        bos = _gb(d.get("Boş Alan"))
        if toplam > 0:
            doluluk = 100 * (toplam - bos) / toplam
            if doluluk >= 98:
                uyarilar.append(("uyari", "%s neredeyse dolu (%%%.0f) — eski kayıtların üzerine "
                                 "yazılıyor olabilir" % (ad, doluluk)))

    # Disk hiç yoksa (NVR'da olmalı)
    if not veri.get("diskler"):
        uyarilar.append(("uyari", "Cihazda disk görünmüyor — kayıt yapılamıyor olabilir"))

    # RAID bozuk mu
    for r in veri.get("raid", []):
        durum = str(r.get("Durum", "")).lower()
        if durum and not any(x in durum for x in ("normal", "ok", "healthy", "clean", "active")):
            uyarilar.append(("hata", "RAID dizisi sağlıklı değil: %s — durum: %s"
                             % (r.get("Ad") or r.get("RAID No"), r.get("Durum"))))

    if not uyarilar:
        uyarilar.append(("bilgi", "Belirgin bir sorun görünmüyor"))
    return uyarilar


def saglik_ozeti(veri):
    """En kötü önem derecesini ve uyarı sayısını döndürür: (önem, uyarılar)."""
    uyarilar = saglik_kontrol(veri)
    oncelik = {"hata": 2, "uyari": 1, "bilgi": 0}
    en_kotu = max((o for o, _ in uyarilar), key=lambda o: oncelik[o])
    return en_kotu, uyarilar


# --------------------------------------------------------------------------- karşılaştırma

def _sistem_sozluk(veri):
    return {a: d for a, d in veri.get("sistem", [])}


def karsilastir(eski, yeni):
    """İki yedek verisini karşılaştırır → değişiklik listesi [(tur, metin)].

    tur: 'ekle' (yeşil), 'cikar' (kırmızı), 'degis' (sarı)
    """
    degisiklikler = []

    # Sistem / firmware
    se, sy = _sistem_sozluk(eski), _sistem_sozluk(yeni)
    for alan in ("Yazılım Sürümü", "Cihaz Adı", "Model"):
        if se.get(alan) and sy.get(alan) and se[alan] != sy[alan]:
            degisiklikler.append(("degis", "%s değişti: '%s' → '%s'" % (alan, se[alan], sy[alan])))

    # Ağ (IP) değişiklikleri — ilk NIC
    def ilk_ip(v):
        return (v.get("ag") or [{}])[0].get("IP Adresi", "")
    if ilk_ip(eski) and ilk_ip(yeni) and ilk_ip(eski) != ilk_ip(yeni):
        degisiklikler.append(("degis", "Cihaz IP'si değişti: %s → %s" % (ilk_ip(eski), ilk_ip(yeni))))

    # Kameralar
    ke = {_kamera_anahtari(k): k for k in eski.get("kameralar", [])}
    ky = {_kamera_anahtari(k): k for k in yeni.get("kameralar", [])}
    for anahtar in ky.keys() - ke.keys():
        k = ky[anahtar]
        degisiklikler.append(("ekle", "Yeni kamera: %s (%s, kanal %s)"
                              % (k.get("Kamera Adı") or "?", k.get("IP Adresi", ""), k.get("Kanal", "?"))))
    for anahtar in ke.keys() - ky.keys():
        k = ke[anahtar]
        degisiklikler.append(("cikar", "Kamera çıkarıldı: %s (%s, kanal %s)"
                              % (k.get("Kamera Adı") or "?", k.get("IP Adresi", ""), k.get("Kanal", "?"))))
    for anahtar in ke.keys() & ky.keys():
        a, b = ke[anahtar], ky[anahtar]
        etiket = "%s (kanal %s)" % (b.get("Kamera Adı") or b.get("IP Adresi", ""), b.get("Kanal", "?"))
        for alan in ("IP Adresi", "Kamera Adı"):
            if a.get(alan, "") != b.get(alan, "") and (a.get(alan) or b.get(alan)):
                degisiklikler.append(("degis", "%s — %s: '%s' → '%s'"
                                      % (etiket, alan, a.get(alan, ""), b.get(alan, ""))))
        dea, deb = a.get("Bağlantı Durumu", ""), b.get("Bağlantı Durumu", "")
        if dea != deb and (dea or deb):
            tur = "cikar" if deb and deb != "Bağlı" else "ekle"
            degisiklikler.append((tur, "%s — bağlantı: '%s' → '%s'" % (etiket, dea or "?", deb or "?")))

    # Diskler (sayı ve sağlık)
    de, dy = eski.get("diskler", []), yeni.get("diskler", [])
    if len(de) != len(dy):
        degisiklikler.append(("degis", "Disk sayısı değişti: %d → %d" % (len(de), len(dy))))
    se_disk = {d.get("Disk Adı") or d.get("No"): d for d in de}
    for d in dy:
        anahtar = d.get("Disk Adı") or d.get("No")
        onceki = se_disk.get(anahtar)
        if onceki and str(onceki.get("Sağlık Durumu")) != str(d.get("Sağlık Durumu")):
            degisiklikler.append(("degis", "Disk %s sağlık durumu: '%s' → '%s'"
                                  % (anahtar, onceki.get("Sağlık Durumu"), d.get("Sağlık Durumu"))))

    if not degisiklikler:
        degisiklikler.append(("bilgi", "İki yedek arasında belirgin bir fark yok"))
    return degisiklikler
