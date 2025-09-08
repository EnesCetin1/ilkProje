@echo off
REM Tek tıkla PyInstaller ile EXE oluşturma (console yok, simge ekli)

REM Script ve icon dosyasının adı
set SCRIPT=otoping.py
set ICON=icon.ico

REM Mevcut dizine git
cd /d %~dp0

REM Önce eski build ve dist klasörlerini temizle
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist %SCRIPT%.spec del /q %SCRIPT%.spec

REM EXE oluştur
python -m PyInstaller --onefile --windowed --icon=%ICON% %SCRIPT%

echo.
echo EXE olusturuldu! dist klasorune bakabilirsiniz.
pause
