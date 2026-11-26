; NVR Yedekleme — Windows kurulum sihirbazı (Inno Setup 6)
; Derleme:  iscc /DSurum=4.0.0 build\kurulum.iss
; Girdi:    dist\NVR_Yedekleme\   (PyInstaller çıktısı)
; Çıktı:    dist\NVR_Yedekleme_Setup_<surum>.exe

#ifndef Surum
  #define Surum "4.0.0"
#endif
#define UygAd "NVR Yedekleme"
#define Marka "TISE"
#define UygExe "NVR_Yedekleme.exe"
#define GorevAdi "NVR_Otomatik_Yedek"

[Setup]
; AppId sabit kalmalı: yeni sürüm kurulunca eskisinin üzerine güncelleme yapar.
AppId={{6F0B2C4E-8A3D-4E61-9B57-2D7C1A9E5F30}
AppName={#Marka} {#UygAd}
AppVersion={#Surum}
AppVerName={#UygAd} {#Surum}
AppPublisher=TISE
DefaultDirName={autopf}\{#Marka} {#UygAd}
DefaultGroupName={#Marka} {#UygAd}
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\dist
OutputBaseFilename=NVR_Yedekleme_Setup_{#Surum}
SetupIconFile=..\assets\uygulama.ico
UninstallDisplayIcon={app}\{#UygExe}
UninstallDisplayName={#UygAd}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
; Tepside açık eski sürüm kurulumdan önce kapatılır (gerekirse zorla)
CloseApplications=force
; Kurulum bitince Windows simge önbelleğini yeniler (eski masaüstü ikonu kalmasın)
ChangesAssociations=yes
RestartApplications=no
VersionInfoVersion={#Surum}
VersionInfoDescription={#UygAd} Kurulum

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "masaustu"; Description: "Masaüstüne kısayol oluştur"; GroupDescription: "Kısayollar:"
Name: "baslangic"; Description: "Windows açılınca sistem tepsisinde otomatik başlat (otomatik yedek alınan bilgisayar için önerilir)"; GroupDescription: "Başlangıç:"

[Dirs]
; Yedekler / ayarlar: tüm kullanıcılar ve otomatik görev (SYSTEM) yazabilsin.
Name: "{commondocs}\{#UygAd}"; Permissions: users-modify

[Files]
Source: "..\dist\NVR_Yedekleme\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#UygAd}"; Filename: "{app}\{#UygExe}"; IconFilename: "{app}\{#UygExe}"
Name: "{group}\Yedek Klasörü"; Filename: "{commondocs}\{#UygAd}"
Name: "{group}\{#UygAd} Kaldır"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#UygAd}"; Filename: "{app}\{#UygExe}"; IconFilename: "{app}\{#UygExe}"; Tasks: masaustu

[Run]
Filename: "{app}\{#UygExe}"; Description: "{#UygAd} uygulamasını başlat"; Flags: nowait postinstall skipifsilent runasoriginaluser

[Registry]
; Uygulamadaki Ayarlar > "Windows açılınca otomatik başlat" ile aynı kayıt
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "TISE NVR Yedekleme"; ValueData: """{app}\{#UygExe}"" --tepside"; Tasks: baslangic; Flags: uninsdeletevalue

[UninstallRun]
; Aylık otomatik yedek görevi varsa kaldır (yoksa hata vermeden geçer).
Filename: "{sys}\schtasks.exe"; Parameters: "/Delete /TN ""{#GorevAdi}"" /F"; Flags: runhidden; RunOnceId: "GoreviKaldir"

[Messages]
turkish.FinishedLabel=Kurulum tamamlandı. Yedekleriniz "Belgeler (Ortak)\{#UygAd}" klasörüne kaydedilir; kaldırma işlemi yedekleri silmez.
