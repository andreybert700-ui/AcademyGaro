@echo off
setlocal
cd /d "%~dp0"
py -3.12 -m venv .build || goto fail
.build\Scripts\python -m pip install -r requirements.txt pyinstaller || goto fail
.build\Scripts\python -m PyInstaller --clean --noconfirm --onefile --windowed --name AcademyGaro garo.py || goto fail
echo Ready: dist\AcademyGaro.exe
:fail
pause
