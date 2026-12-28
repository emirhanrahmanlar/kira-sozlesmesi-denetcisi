@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python bulunamadi. https://www.python.org adresinden Python 3.10 veya ustunu kur.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Ilk kurulum yapiliyor, birkac dakika surebilir...
  python -m venv .venv
)
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo Kurulum tamamlanamadi. Internet baglantisini kontrol et.
  pause
  exit /b 1
)
if not exist ".env" copy ".env.example" ".env" >nul
echo Uygulama aciliyor: http://127.0.0.1:5000  (kapatmak icin bu pencereyi kapat)
".venv\Scripts\python.exe" app.py --tarayici
pause
