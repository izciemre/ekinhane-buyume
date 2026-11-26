@echo off
REM Windows'ta elle derleme. Gerekenler: Python 3.12 (64-bit), Inno Setup 6 (https://jrsoftware.org)
cd /d "%~dp0\.."
python -m venv .venv || goto :hata
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip >nul
pip install -r requirements-build.txt || goto :hata
python -m pytest -q tests || goto :hata
python build\surum_bilgisi.py || goto :hata
pyinstaller --noconfirm --clean NVR_Yedekleme.spec || goto :hata
for /f "tokens=2 delims==" %%v in ('findstr /b "SURUM" nvr_yedekleme\__init__.py') do set SURUM=%%~v
set SURUM=%SURUM: =%
set SURUM=%SURUM:"=%
set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist %ISCC% set ISCC="%ProgramFiles%\Inno Setup 6\ISCC.exe"
%ISCC% /DSurum=%SURUM% build\kurulum.iss || goto :hata
echo.
echo Tamam: dist\NVR_Yedekleme_Setup_%SURUM%.exe
goto :eof
:hata
echo DERLEME BASARISIZ
exit /b 1
