"""Mail bildirimi — kendi (firma / Gmail / Office 365 ...) hesabınızla SMTP üzerinden.

- Otomatik yedek bitince özet mail (her seferinde ya da yalnızca sorun olunca)
- Gönderilemezse kuyruğa (.eml) alınır; sonraki otomatik yedekte / tepside tekrar denenir
- SMTP şifresi bu bilgisayara özel DPAPI ile saklanır (guvenli_depo)

Ek: her cihazın yedek zip'i (Excel + PDF rapor, ham yapılandırma, kamera listesi). Zip içindeki
raporlarda cihaz kullanıcı adı ve şifresi bulunur; mail gövdesinde şifre yer almaz.
"""

import datetime as dt
import email.policy
import html
import logging
import mimetypes
import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from . import MARKA, UYGULAMA_ADI, guvenli_depo, yollar

log = logging.getLogger("nvr_yedek")

ZAMAN_ASIMI = 30
EK_SINIRI = 20 * 1024 * 1024  # çoğu sunucu ~25 MB kabul eder

# Hazır ayarlar: (ad, sunucu, port, güvenlik). "{alan}" mail adresinin alan adıyla dolar.
HAZIR = [
    ("Firma maili (hosting / cPanel)", "mail.{alan}", 465, "ssl"),
    ("Gmail / Google Workspace", "smtp.gmail.com", 465, "ssl"),
    ("Office 365 / Outlook", "smtp.office365.com", 587, "starttls"),
    ("Yandex", "smtp.yandex.com.tr", 465, "ssl"),
    ("Elle gir", "", 587, "starttls"),
]
GUVENLIK = [("ssl", "SSL/TLS (465)"), ("starttls", "STARTTLS (587)"), ("yok", "Şifrelemesiz (25)")]


class MailHatasi(Exception):
    """Kullanıcıya gösterilecek, açıklamalı hata."""


# --------------------------------------------------------------------------- ayarlar

def _config():
    return guvenli_depo.yapilandirma_oku(yollar.config_yolu())


def ayar():
    a = {"acik": False, "hazir": HAZIR[0][0], "sunucu": "", "port": 465, "guvenlik": "ssl",
         "kullanici": "", "sifre": "", "gonderen_adi": "%s NVR Yedekleme" % MARKA, "alicilar": "",
         "ne_zaman": "her", "ek_pdf": False, "ek_zip": True}
    kayitli = dict(_config().get("mail") or {})
    if kayitli.get("sifre"):
        try:
            kayitli["sifre"] = guvenli_depo.ac(kayitli["sifre"])
        except Exception:  # noqa: BLE001
            log.warning("Mail şifresi çözülemedi (başka bilgisayardan kopyalanmış olabilir)")
            kayitli["sifre"] = ""
    a.update(kayitli)
    return a


def kaydet(degerler):
    config = _config()
    kayit = dict(degerler)
    kayit["sifre"] = guvenli_depo.gizle(kayit.get("sifre", ""))
    config["mail"] = kayit
    guvenli_depo.yapilandirma_yaz(yollar.config_yolu(), config)


def alici_listesi(metin):
    return [a.strip() for a in (metin or "").replace(";", ",").replace("\n", ",").split(",")
            if a.strip()]


def hazir_sunucu(hazir_adi, mail_adresi):
    """Hazır ayara göre (sunucu, port, güvenlik)."""
    alan = mail_adresi.split("@", 1)[1].strip() if "@" in (mail_adresi or "") else ""
    for ad, sunucu, port, guv in HAZIR:
        if ad == hazir_adi:
            return (sunucu.replace("{alan}", alan) if alan or "{alan}" not in sunucu else ""), port, guv
    return "", 587, "starttls"


# --------------------------------------------------------------------------- gönderme

def _gmail_mi(a):
    kadi = (a or {}).get("kullanici", "") or ""
    sunucu = (a or {}).get("sunucu", "") or ""
    return "gmail.com" in sunucu.lower() or kadi.lower().endswith("@gmail.com")


UYGULAMA_SIFRESI_IPUCU = (
    "\n\nGmail için NORMAL şifre çalışmaz; 16 haneli 'uygulama şifresi' gerekir:\n"
    "  1) Google Hesabı → Güvenlik → '2 Adımlı Doğrulama'yı açın.\n"
    "  2) 'Uygulama şifreleri'ne girip yeni bir şifre oluşturun.\n"
    "  3) Çıkan 16 haneli şifreyi (boşlukları önemli değil) buraya Şifre alanına yazın.")


def _smtp_hata_metni(h, a=None):
    if isinstance(h, smtplib.SMTPAuthenticationError):
        metin = "Kullanıcı adı / şifre kabul edilmedi."
        return metin + (UYGULAMA_SIFRESI_IPUCU if _gmail_mi(a) else
                        " Gmail ve Office 365'te normal şifre yerine 'uygulama şifresi' gerekir.")
    if isinstance(h, smtplib.SMTPServerDisconnected):
        metin = "Sunucu bağlantıyı beklenmedik şekilde kapattı (genellikle şifre/giriş reddi)."
        return metin + (UYGULAMA_SIFRESI_IPUCU if _gmail_mi(a) else
                        " Kullanıcı adı ve şifreyi, güvenlik (SSL/STARTTLS) ve port seçimini kontrol edin.")
    if isinstance(h, smtplib.SMTPRecipientsRefused):
        return "Alıcı adresi reddedildi: %s" % ", ".join(h.recipients)
    if isinstance(h, smtplib.SMTPSenderRefused):
        return "Gönderen adresi reddedildi (%s). Gönderen, giriş yapılan hesapla aynı olmalı." % h.sender
    if isinstance(h, (TimeoutError, ConnectionRefusedError)) or "timed out" in str(h).lower():
        return "Mail sunucusuna bağlanılamadı (sunucu/port yanlış olabilir veya internet yok)."
    if isinstance(h, ssl.SSLError):
        return "Güvenli bağlantı kurulamadı (SSL/STARTTLS seçimi port ile uyumlu mu?): %s" % h
    if isinstance(h, OSError) and getattr(h, "errno", None) in (11001, -2, -3, 8):
        return "Mail sunucusu bulunamadı: adı doğru mu?"
    return "%s: %s" % (type(h).__name__, h)


def _baglan(a):
    sunucu, port, guv = a["sunucu"].strip(), int(a["port"]), a["guvenlik"]
    if not sunucu:
        raise MailHatasi("Mail sunucusu girilmemiş")
    baglam = ssl.create_default_context()
    if guv == "ssl":
        s = smtplib.SMTP_SSL(sunucu, port, timeout=ZAMAN_ASIMI, context=baglam)
    else:
        s = smtplib.SMTP(sunucu, port, timeout=ZAMAN_ASIMI)
        s.ehlo()
        if guv == "starttls":
            s.starttls(context=baglam)
            s.ehlo()
    if a.get("kullanici") and a.get("sifre"):
        sifre = a["sifre"]
        if _gmail_mi(a):
            sifre = sifre.replace(" ", "")  # Gmail uygulama şifresi boşluksuzdur
        s.login(a["kullanici"].strip(), sifre)
    return s


def mesaj_olustur(a, konu, metin, html_govde=None, ekler=()):
    m = EmailMessage(policy=email.policy.SMTP)
    gonderen = a.get("kullanici", "").strip()
    m["From"] = formataddr((a.get("gonderen_adi") or UYGULAMA_ADI, gonderen))
    m["To"] = ", ".join(alici_listesi(a.get("alicilar")))
    m["Subject"] = konu
    m["Date"] = email.utils.formatdate(localtime=True)
    m["Message-ID"] = make_msgid(domain=gonderen.split("@")[-1] if "@" in gonderen else None)
    m.set_content(metin)
    if html_govde:
        m.add_alternative(html_govde, subtype="html")
    toplam = 0
    atlanan = []
    for yol in ekler:
        if not yol or not os.path.exists(yol):
            continue
        boyut = os.path.getsize(yol)
        if toplam + boyut > EK_SINIRI:
            atlanan.append(os.path.basename(yol))
            continue
        tur, _ = mimetypes.guess_type(yol)
        ana, alt = (tur or "application/octet-stream").split("/", 1)
        with open(yol, "rb") as dosya:
            m.add_attachment(dosya.read(), maintype=ana, subtype=alt,
                             filename=os.path.basename(yol))
        toplam += boyut
    if atlanan:
        log.warning("Boyut sınırı nedeniyle eklenmeyen dosyalar: %s", ", ".join(atlanan))
    return m


def _gonder_mesaj(a, m):
    alicilar = alici_listesi(a.get("alicilar"))
    if not alicilar:
        raise MailHatasi("Alıcı adresi girilmemiş")
    try:
        s = _baglan(a)
        try:
            s.send_message(m, from_addr=a.get("kullanici", "").strip(), to_addrs=alicilar)
        finally:
            try:
                s.quit()
            except Exception:  # noqa: BLE001
                pass
    except MailHatasi:
        raise
    except Exception as h:  # noqa: BLE001
        raise MailHatasi(_smtp_hata_metni(h, a)) from None


def test_gonder(a):
    """Ayarlar sayfasındaki 'Test Maili Gönder'. Başarısızsa MailHatasi."""
    zaman = dt.datetime.now().strftime("%d.%m.%Y %H:%M")
    m = mesaj_olustur(
        a, "[%s NVR Yedek] Test maili" % MARKA,
        "Bu bir test mailidir (%s).\n\nBu maili aldıysanız %s mail ayarları doğru; otomatik "
        "yedek sonuçları bu adrese gönderilecek." % (zaman, UYGULAMA_ADI),
        _html_sablon("Test maili", "<p>Bu maili aldıysanız mail ayarları doğru. Otomatik yedek "
                     "sonuçları bu adrese gönderilecek.</p><p style='color:#78716C'>%s</p>" % zaman))
    _gonder_mesaj(a, m)


# --------------------------------------------------------------------------- kuyruk

def _kuyruk_klasoru():
    return yollar.yol("mail_kuyrugu")


def kuyruga_al(m):
    os.makedirs(_kuyruk_klasoru(), exist_ok=True)
    ad = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".eml"
    with open(os.path.join(_kuyruk_klasoru(), ad), "wb") as dosya:
        dosya.write(m.as_bytes())
    log.info("Mail kuyruğa alındı: %s", ad)


def kuyruk_sayisi():
    k = _kuyruk_klasoru()
    return len([d for d in os.listdir(k) if d.endswith(".eml")]) if os.path.isdir(k) else 0


def kuyrugu_gonder():
    """Bekleyen mailleri gönderir; (gönderilen, kalan) döner."""
    k = _kuyruk_klasoru()
    if not os.path.isdir(k):
        return 0, 0
    a = ayar()
    if not a.get("acik"):
        return 0, kuyruk_sayisi()
    from email import message_from_binary_file
    gonderilen = 0
    for ad in sorted(d for d in os.listdir(k) if d.endswith(".eml")):
        yol = os.path.join(k, ad)
        try:
            with open(yol, "rb") as dosya:
                m = message_from_binary_file(dosya, policy=email.policy.SMTP)
            _gonder_mesaj(a, m)
            os.remove(yol)
            gonderilen += 1
        except MailHatasi as h:
            log.info("Kuyruktaki mail hâlâ gönderilemedi: %s", h)
            break  # bağlantı yoksa diğerlerini de denemeye gerek yok
        except OSError:
            log.warning("Kuyruk dosyası okunamadı: %s", ad, exc_info=True)
    return gonderilen, kuyruk_sayisi()


# --------------------------------------------------------------------------- yedek raporu

def sorunlu_mu(s):
    return (not s.get("basari")) or bool(s.get("eksik")) or s.get("saglik") in ("hata", "uyari")


def _html_sablon(baslik, icerik):
    return """<!doctype html><html><body style="margin:0;background:#F5F5F4;font-family:Segoe UI,Arial,sans-serif;color:#1C1917">
<table width="100%%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:24px 12px">
<table width="640" cellpadding="0" cellspacing="0" style="background:#fff;border:1px solid #E7E5E4;border-radius:8px">
<tr><td style="background:#1C1917;padding:14px 22px;border-radius:8px 8px 0 0;color:#fff;font-weight:700;font-size:15px">%s <span style="color:#A8A29E;font-weight:400">NVR Yedekleme</span></td></tr>
<tr><td style="padding:22px"><div style="width:24px;height:3px;background:#EF2F5E;margin-bottom:12px"></div>
<h2 style="margin:0 0 14px;font-size:19px">%s</h2>%s</td></tr></table>
<p style="color:#A8A29E;font-size:11px">Bu mail %s tarafından otomatik gönderildi.</p>
</td></tr></table></body></html>""" % (html.escape(MARKA), html.escape(baslik), icerik,
                                       html.escape(UYGULAMA_ADI))


def yedek_maili(a, firma, sonuclar, otomatik=True):
    """Yedek sonucundan mail (EmailMessage) oluşturur."""
    toplam = len(sonuclar)
    basarili = sum(1 for s in sonuclar if s.get("basari"))
    sorunlu = [s for s in sonuclar if sorunlu_mu(s)]
    zaman = dt.datetime.now().strftime("%d.%m.%Y %H:%M")
    yer = firma or "Yedek"
    if not sorunlu:
        konu = "[%s NVR Yedek] %s — %d/%d cihaz yedeklendi" % (MARKA, yer, basarili, toplam)
        baslik = "Tüm cihazlar yedeklendi"
    elif basarili < toplam:
        konu = "[%s NVR Yedek] ⚠ %s — %d cihaz yedeklenemedi (%d/%d)" % (
            MARKA, yer, toplam - basarili, basarili, toplam)
        baslik = "%d cihaz yedeklenemedi" % (toplam - basarili)
    else:
        konu = "[%s NVR Yedek] ⚠ %s — %d cihazda uyarı var (%d/%d yedeklendi)" % (
            MARKA, yer, len(sorunlu), basarili, toplam)
        baslik = "Yedek alındı, %d cihazda uyarı var" % len(sorunlu)

    satirlar_txt = []
    satirlar_html = []
    for s in sonuclar:
        ozet = s.get("ozet") or {}
        model = ozet.get("model") or s.get("ad") or ""
        if not s.get("basari"):
            durum, renk = "YEDEKLENEMEDİ", "#DC2626"
            detay = [s.get("hata") or "bilinmeyen hata"]
        else:
            durum, renk = "Yedeklendi", "#059669"
            detay = []
            if ozet.get("kamera"):
                detay.append("%d/%d kamera bağlı, %d disk" % (ozet.get("bagli", 0), ozet["kamera"],
                                                             ozet.get("disk", 0)))
            for onem, metin in s.get("uyarilar") or []:
                if onem in ("hata", "uyari"):
                    detay.append(("❗ " if onem == "hata" else "⚠ ") + metin)
                    renk = "#DC2626" if onem == "hata" else ("#B45309" if renk != "#DC2626" else renk)
            detay += ["Eksik bölüm: %s" % e for e in (s.get("eksik") or [])]
        satirlar_txt.append("- %s %s %s: %s%s" % (s.get("ip", "?"), s.get("marka", ""), model, durum,
                                                   "".join("\n    " + d for d in detay)))
        satirlar_html.append(
            "<tr><td style='padding:10px 8px;border-top:1px solid #E7E5E4;vertical-align:top'>"
            "<b>%s</b><br><span style='color:#78716C;font-size:12px'>%s %s</span></td>"
            "<td style='padding:10px 8px;border-top:1px solid #E7E5E4;vertical-align:top'>"
            "<b style='color:%s'>%s</b>%s</td></tr>" % (
                html.escape(s.get("ip", "?")), html.escape(s.get("marka", "")), html.escape(model),
                renk, durum, "".join("<br><span style='font-size:12px'>%s</span>" % html.escape(d)
                                     for d in detay)))

    tur = "Otomatik yedek" if otomatik else "Yedek"
    metin = "%s — %s\n%s: %d/%d cihaz yedeklendi.\n\n%s\n\nYedekler: %s\n" % (
        yer, zaman, tur, basarili, toplam, "\n".join(satirlar_txt), yollar.veri_klasoru())
    icerik = ("<p style='margin:0 0 14px;color:#44403C'><b>%s</b> · %s · %s: <b>%d/%d</b> cihaz "
              "yedeklendi</p><table width='100%%' cellpadding='0' cellspacing='0' "
              "style='font-size:14px'>%s</table><p style='color:#78716C;font-size:12px;"
              "margin-top:16px'>Yedekler: %s</p>") % (
        html.escape(yer), zaman, tur, basarili, toplam, "".join(satirlar_html),
        html.escape(yollar.veri_klasoru()))
    ekler = []
    for s in sonuclar:
        if s.get("basari"):
            if a.get("ek_pdf"):
                ekler.append(s.get("pdf"))
            if a.get("ek_zip"):
                ekler.append(s.get("zip"))
    return mesaj_olustur(a, konu, metin, _html_sablon(baslik, icerik), ekler)


def yedek_sonucunu_bildir(firma, sonuclar, otomatik=True):
    """Ayarlara göre mail gönderir. Dönüş: 'gonderildi' | 'kuyruk' | 'gerek_yok' | 'kapali'."""
    a = ayar()
    if not a.get("acik") or not sonuclar:
        return "kapali"
    if a.get("ne_zaman") == "sorun" and not any(sorunlu_mu(s) for s in sonuclar):
        return "gerek_yok"
    m = yedek_maili(a, firma, sonuclar, otomatik)
    try:
        kuyrugu_gonder()
        _gonder_mesaj(a, m)
        log.info("Yedek sonucu maili gönderildi: %s", m["Subject"])
        return "gonderildi"
    except MailHatasi as h:
        log.warning("Mail gönderilemedi, kuyruğa alındı: %s", h)
        kuyruga_al(m)
        return "kuyruk"


def elle_gonder(firma, sonuclar):
    """Yedekleme sayfasındaki 'Maille Gönder': ayardaki 'ne zaman' seçimine bakmadan gönderir."""
    a = ayar()
    if not a.get("sunucu") or not a.get("kullanici"):
        raise MailHatasi("Mail ayarları yapılmamış. Ayarlar > Mail bildirimi bölümünden ayarlayın.")
    _gonder_mesaj(a, yedek_maili(a, firma, sonuclar, otomatik=False))
    return ", ".join(alici_listesi(a.get("alicilar")))
