@echo off
REM EkinAds panelini baslatir ve tarayicida acar.
REM Veri klasoru: OneDrive varsa OneDrive\EkinAds-Veri (iki bilgisayarda ayni veri), yoksa Belgeler\EkinAds-Veri.
cd /d "%~dp0"
if defined OneDrive (set "DataDir=%OneDrive%\EkinAds-Veri") else (set "DataDir=%USERPROFILE%\Documents\EkinAds-Veri")
echo Veri klasoru: %DataDir%
start "" http://localhost:5080
dotnet run --project EkinAds.Web -c Release --urls http://localhost:5080
pause
