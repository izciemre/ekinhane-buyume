"""Zamanlayıcı — Windows Görev Zamanlayıcı (schtasks) ile aylık otomatik yedek.

Görev XML tanımıyla kaydedilir:
  - SYSTEM hesabı: oturum açık olmasa da çalışır.
  - StartWhenAvailable: PC o gün kapalıysa açılışta kaçan çalıştırma telafi edilir.
  - Ayda bir, belirlenen gün ve saatte.
Görevi SYSTEM olarak kaydetmek tek seferlik yönetici yetkisi ister.
"""

import os
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

GOREV_ADI = "NVR_Otomatik_Yedek"
_PENCERESIZ = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW


def yonetici_mi():
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:  # noqa: BLE001
        return False


def yonetici_olarak_yeniden_baslat(argumanlar=""):
    """Programı UAC onayıyla yönetici olarak yeniden açar. Başarılıysa True."""
    try:
        import ctypes
        if getattr(sys, "frozen", False):
            exe, param = sys.executable, argumanlar
        else:
            exe = sys.executable
            param = '"%s" %s' % (os.path.abspath(sys.argv[0]), argumanlar)
        sonuc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, param, None, 1)
        return sonuc > 32
    except Exception:  # noqa: BLE001
        return False


def _gorev_xml(exe_yol, gun, saat, veri_klasoru):
    sa, dk = saat.split(":")
    baslangic = "2024-01-%02dT%02d:%02d:00" % (int(gun), int(sa), int(dk))
    argumanlar = '--otomatik --veri "%s"' % veri_klasoru
    return """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>NVR kayıt cihazlarının aylık otomatik yedeği</Description>
  </RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>%s</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByMonth>
        <DaysOfMonth><Day>%d</Day></DaysOfMonth>
        <Months>
          <January/><February/><March/><April/><May/><June/>
          <July/><August/><September/><October/><November/><December/>
        </Months>
      </ScheduleByMonth>
    </CalendarTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>S-1-5-18</UserId>
      <RunLevel>HighestAvailable</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <ExecutionTimeLimit>PT2H</ExecutionTimeLimit>
    <Enabled>true</Enabled>
    <WakeToRun>true</WakeToRun>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>%s</Command>
      <Arguments>%s</Arguments>
      <WorkingDirectory>%s</WorkingDirectory>
    </Exec>
  </Actions>
</Task>""" % (baslangic, int(gun), escape(exe_yol), escape(argumanlar),
              escape(os.path.dirname(exe_yol)))


def _schtasks(argumanlar):
    try:
        sonuc = subprocess.run(["schtasks"] + argumanlar, capture_output=True, text=True,
                               encoding="mbcs" if sys.platform == "win32" else "utf-8",
                               errors="replace", creationflags=_PENCERESIZ)
        return sonuc.returncode == 0, (sonuc.stdout or "") + (sonuc.stderr or "")
    except OSError as hata:
        return False, str(hata)


def kur(exe_yol, gun, saat, veri_klasoru, gorev_adi=GOREV_ADI):
    xml = _gorev_xml(exe_yol, gun, saat, veri_klasoru)
    fd, yol = tempfile.mkstemp(".xml")
    os.close(fd)
    try:
        with open(yol, "w", encoding="utf-16") as dosya:
            dosya.write(xml)
        basari, cikti = _schtasks(["/Create", "/TN", gorev_adi, "/XML", yol, "/F"])
        return basari, cikti.strip()
    finally:
        try:
            os.remove(yol)
        except OSError:
            pass


def durum(gorev_adi=GOREV_ADI):
    basari, cikti = _schtasks(["/Query", "/TN", gorev_adi, "/FO", "LIST", "/V"])
    return basari, cikti.strip()


def kaldir(gorev_adi=GOREV_ADI):
    basari, cikti = _schtasks(["/Delete", "/TN", gorev_adi, "/F"])
    return basari, cikti.strip()


def calistir(gorev_adi=GOREV_ADI):
    basari, cikti = _schtasks(["/Run", "/TN", gorev_adi])
    return basari, cikti.strip()
