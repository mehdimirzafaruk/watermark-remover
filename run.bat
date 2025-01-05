@echo off
setlocal

REM Python kurulu mu kontrol et
python --version >nul 2>&1
if errorlevel 1 (
    echo [HATA] Python yüklü degil!
    echo Python'u kurmanız gerekir: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Gerekli kütüphaneleri kontrol et ve kur
if exist requirements.txt (
    python -c "import importlib.util; reqs = open('requirements.txt').read().split(); missing = [r.split('==')[0].split('>=')[0] for r in reqs if not importlib.util.find_spec(r.split('==')[0].split('>=')[0].replace('-', '_'))]; missing and __import__('subprocess').run(['python', '-m', 'pip', 'install'] + missing)"
)

REM Uygulamayı çalıştır
python main.py
pause
