"""Derleme sırasında mail varsayılanlarını exe'ye gömer.

Değerler ortam değişkenlerinden (GitHub Actions'ta repository secrets) okunur ve
nvr_yedekleme/_gomulu.py dosyasına yazılır. Bu dosya .gitignore'dadır; depoya
asla girmez. Değişken yoksa boş bırakılır ve kullanıcı Ayarlar'dan girer.

  NVR_BREVO_API_KEY     Brevo API anahtarı (xkeysib-...)
  NVR_MAIL_GONDEREN     Brevo'da doğrulanmış gönderen adresi
  NVR_MAIL_ALICILAR     Virgülle ayrılmış alıcılar
  NVR_MAIL_GONDEREN_AD  (isteğe bağlı) Gönderen adı
"""
import os

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ayar = {
    "api_anahtari": os.environ.get("NVR_BREVO_API_KEY", "").strip(),
    "gonderen_adres": os.environ.get("NVR_MAIL_GONDEREN", "").strip(),
    "gonderen_ad": os.environ.get("NVR_MAIL_GONDEREN_AD", "").strip() or "NVR Yedek",
    "alicilar": [a.strip() for a in os.environ.get("NVR_MAIL_ALICILAR", "").split(",") if a.strip()],
}
with open(os.path.join(KOK, "nvr_yedekleme", "_gomulu.py"), "w", encoding="utf-8") as f:
    f.write("# Otomatik üretildi (build/gomulu_olustur.py) — depoya eklemeyin.\n")
    f.write("GOMULU_MAIL = %r\n" % ayar)
print("Gömülü mail ayarı: API anahtarı %s, gönderen %s, %d alıcı" % (
    "VAR" if ayar["api_anahtari"] else "YOK", ayar["gonderen_adres"] or "YOK", len(ayar["alicilar"])))
