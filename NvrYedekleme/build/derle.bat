@echo off
REM Windows'ta elle derleme. Python 3.12 (64-bit) kurulu olmalı.
cd /d "%~dp0\.."
python -m venv .venv || goto :hata
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip >nul
pip install -r requirements-build.txt || goto :hata
python -m pytest -q tests || goto :hata
python build\surum_bilgisi.py || goto :hata
pyinstaller --noconfirm --clean NVR_Yedekleme.spec || goto :hata
echo.
echo Tamam: dist\NVR_Yedekleme.exe
goto :eof
:hata
echo DERLEME BASARISIZ
exit /b 1
