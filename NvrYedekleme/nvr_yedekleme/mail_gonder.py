"""Mail gönderimi — Brevo API (443) + SMTP (587) yedeği + kuyruk.

Öncelik sırası:
  1) Brevo HTTP API (api.brevo.com, 443) — kurumsal güvenlik duvarları 443'ü
     nadiren engellediği için en güvenilir yol.
  2) SMTP (ör. smtp-relay.brevo.com, 587) — API başarısızsa denenir.
  3) İkisi de olmazsa mail kuyruğa alınır; sonraki çalışmada tekrar denenir.
"""

import base64
import datetime as dt
import json
import os
import smtplib
import ssl
import uuid
from email.message import EmailMessage
from email.utils import formatdate

import requests

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"
HTTP_ZAMAN_ASIMI = 30


def _ekleri_oku(ekler):
    sonuc = []
    for yol in ekler or []:
        if yol and os.path.exists(yol):
            with open(yol, "rb") as dosya:
                sonuc.append((os.path.basename(yol), dosya.read()))
    return sonuc


def _api_ile_gonder(ayar, konu, govde, ekli_veriler):
    anahtar = ayar.get("api_anahtari", "")
    if not anahtar:
        raise ValueError("API anahtarı tanımlı değil")
    govde_json = {
        "sender": {"name": ayar.get("gonderen_ad") or "NVR Yedek", "email": ayar["gonderen_adres"]},
        "to": [{"email": a} for a in ayar["alicilar"]],
        "subject": konu,
        "textContent": govde,
    }
    if ekli_veriler:
        govde_json["attachment"] = [
            {"name": ad, "content": base64.b64encode(veri).decode("ascii")}
            for ad, veri in ekli_veriler
        ]
    yanit = requests.post(
        BREVO_API_URL,
        headers={"api-key": anahtar, "content-type": "application/json", "accept": "application/json"},
        json=govde_json,
        timeout=HTTP_ZAMAN_ASIMI,
    )
    if yanit.status_code not in (200, 201, 202):
        raise requests.RequestException(
            "Brevo API reddetti (HTTP %s): %s" % (yanit.status_code, yanit.text[:200]))
    return "API"


def _smtp_ile_gonder(ayar, konu, govde, ekli_veriler):
    smtp = ayar.get("smtp") or {}
    sunucu = smtp.get("sunucu")
    if not sunucu:
        raise ValueError("SMTP sunucusu tanımlı değil")
    mesaj = EmailMessage()
    mesaj["From"] = "%s <%s>" % (ayar.get("gonderen_ad") or "NVR Yedek", ayar["gonderen_adres"])
    mesaj["To"] = ", ".join(ayar["alicilar"])
    mesaj["Subject"] = konu
    mesaj["Date"] = formatdate(localtime=True)
    mesaj.set_content(govde)
    for ad, veri in ekli_veriler:
        mesaj.add_attachment(veri, maintype="application", subtype="octet-stream", filename=ad)
    with smtplib.SMTP(sunucu, int(smtp.get("port", 587)), timeout=HTTP_ZAMAN_ASIMI) as b:
        b.ehlo()
        b.starttls(context=ssl.create_default_context())
        b.ehlo()
        if smtp.get("kullanici"):
            b.login(smtp["kullanici"], smtp.get("sifre", ""))
        b.send_message(mesaj)
    return "SMTP"


def ayar_tamam_mi(ayar):
    """Gönderim için asgari ayar var mı? (alıcı + gönderen + API veya SMTP)"""
    if not ayar.get("alicilar") or not ayar.get("gonderen_adres"):
        return False
    return bool((ayar.get("api_anahtari") or "").strip() or (ayar.get("smtp") or {}).get("sunucu"))


def gonder(ayar, konu, govde, ekler=None):
    if not ayar.get("alicilar"):
        raise RuntimeError("Alıcı mail adresi tanımlı değil")
    if not ayar.get("gonderen_adres"):
        raise RuntimeError("Gönderen mail adresi tanımlı değil")
    ekli_veriler = _ekleri_oku(ekler)
    hatalar = []
    if (ayar.get("api_anahtari") or "").strip():
        try:
            return _api_ile_gonder(ayar, konu, govde, ekli_veriler)
        except Exception as hata:  # noqa: BLE001 — sıradaki yöntem denenecek
            hatalar.append("API: %s" % hata)
    if (ayar.get("smtp") or {}).get("sunucu"):
        try:
            return _smtp_ile_gonder(ayar, konu, govde, ekli_veriler)
        except Exception as hata:  # noqa: BLE001
            hatalar.append("SMTP: %s" % hata)
    raise RuntimeError(" | ".join(hatalar) if hatalar else
                       "Mail ayarı yok (ne API anahtarı ne SMTP tanımlı)")


def kuyruga_al(kuyruk_klasoru, konu, govde, ekler, sebep=""):
    os.makedirs(kuyruk_klasoru, exist_ok=True)
    kayit = {
        "konu": konu,
        "govde": govde,
        "ekler": [os.path.abspath(y) for y in (ekler or []) if y and os.path.exists(y)],
        "zaman": dt.datetime.now().isoformat(timespec="seconds"),
        "son_hata": sebep,
    }
    yol = os.path.join(kuyruk_klasoru, "mail_%s_%s.json" % (
        dt.datetime.now().strftime("%Y%m%d%H%M%S"), uuid.uuid4().hex[:6]))
    with open(yol, "w", encoding="utf-8") as dosya:
        json.dump(kayit, dosya, ensure_ascii=False, indent=2)
    return yol


def kuyruk_sayisi(kuyruk_klasoru):
    if not os.path.isdir(kuyruk_klasoru):
        return 0
    return len([a for a in os.listdir(kuyruk_klasoru) if a.endswith(".json")])


def kuyrugu_gonder(ayar, kuyruk_klasoru):
    if not os.path.isdir(kuyruk_klasoru):
        return 0, 0
    gonderilen = 0
    for ad in sorted(a for a in os.listdir(kuyruk_klasoru) if a.endswith(".json")):
        yol = os.path.join(kuyruk_klasoru, ad)
        try:
            with open(yol, encoding="utf-8") as dosya:
                kayit = json.load(dosya)
        except (ValueError, OSError):
            continue
        try:
            gonder(ayar, kayit["konu"], kayit["govde"], kayit.get("ekler"))
            os.remove(yol)
            gonderilen += 1
        except Exception:  # noqa: BLE001 — kuyrukta kalır
            pass
    return gonderilen, kuyruk_sayisi(kuyruk_klasoru)


def gonder_veya_kuyrukla(ayar, kuyruk_klasoru, konu, govde, ekler=None):
    try:
        return "gonderildi", gonder(ayar, konu, govde, ekler)
    except Exception as hata:  # noqa: BLE001
        kuyruga_al(kuyruk_klasoru, konu, govde, ekler, str(hata))
        return "kuyruklandi", str(hata)
