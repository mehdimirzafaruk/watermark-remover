@echo off
title Filigran Kaldirici - Kurulum

echo.
echo   Filigran Kaldirici - Kurulum
echo   ----------------------------
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [HATA] Python bulunamadi.
    echo Python 3.9+ kurun: https://www.python.org/downloads/
    echo Kurulum sirasinda "Add Python to PATH" secili olsun.
    pause
    exit /b 1
)

echo Bagimliliklar yukleniyor...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [HATA] Paketler yuklenemedi.
    pause
    exit /b 1
)

where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo.
    echo [NOT] ffmpeg bulunamadi. Cikti videolarda ses olmayacak.
    echo Eklemek icin: winget install Gyan.FFmpeg
)

echo.
echo Kurulum tamam. Baslatmak icin run.vbs veya run.bat.
echo.
pause
