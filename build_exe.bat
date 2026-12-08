@echo off
rem Baut dist\AVR Network Remote.exe (eine einzelne Datei).
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv || python -m venv .venv
)
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt pyinstaller
".venv\Scripts\python.exe" tools\make_icon.py
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --name "AVR Network Remote" ^
    --icon "avr_remote\ui\icons\app.ico" ^
    --add-data "avr_remote\ui\icons;avr_remote\ui\icons" ^
    --version-file "tools\version_info.txt" ^
    --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtWebEngineWidgets ^
    --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick --exclude-module PySide6.Qt3DCore ^
    --exclude-module PySide6.QtMultimedia --exclude-module PySide6.QtPdf --exclude-module PySide6.QtCharts ^
    --exclude-module PySide6.QtDataVisualization --exclude-module PySide6.QtOpenGL ^
    --exclude-module tkinter ^
    run_avr_remote.py
echo.
echo Fertig: dist\AVR Network Remote.exe
