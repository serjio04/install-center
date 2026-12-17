# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec для Install Center (PySide6 + QML) — ОДИН ФАЙЛ (onefile).

То же, что InstallCenter.spec (onedir), но результат — один самодостаточный
InstallCenter.exe в dist/ (распаковывается во временную папку при старте).
Удобно переносить на другие ПК одним файлом.
"""
import os
from PyInstaller.utils.hooks import collect_submodules

proj = SPECPATH

# --- данные: QML, ассеты, иконки ---
datas = [
    (os.path.join(proj, 'qml'), 'qml'),
    (os.path.join(proj, 'assets'), 'assets'),
]
for _f in ('app.ico', 'icon64.png', 'BEHRINGER_2902_X64_2.8.40.zip'):
    _p = os.path.join(proj, _f)
    if os.path.isfile(_p):
        datas.append((_p, '.'))

# --- скрытые импорты: backend + пакет core ---
hiddenimports = ['backend', 'core', 'core.logic']
try:
    hiddenimports += collect_submodules('core')
except Exception:
    pass

# --- VC++ runtime: Qt6 импортирует msvcp140/concrt140, PyInstaller их не кладёт ---
_vc_binaries = []
_sys32 = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32')
for _n in ('msvcp140.dll', 'concrt140.dll'):
    _p = os.path.join(_sys32, _n)
    if os.path.isfile(_p):
        _vc_binaries.append((_p, '.'))

a = Analysis(
    [os.path.join(proj, 'main.py')],
    pathex=[proj],
    binaries=_vc_binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

# --- вычистка неиспользуемых тяжёлых Qt-модулей (WebEngine ~195 МБ и др.) ---
_DROP_PREFIXES = (
    'Qt6WebEngine', 'Qt6WebChannel', 'Qt6Pdf', 'Qt6Quick3D',
    'Qt6Charts', 'Qt6Graphs', 'Qt6GraphWidgets', 'Qt6DataVisualization',
    'Qt6Bluetooth', 'Qt6Nfc', 'Qt6Positioning', 'Qt6PositioningQuick',
    'Qt6Sensors', 'Qt6SensorsQuick', 'Qt6SerialPort', 'Qt6SpatialAudio',
    'Qt6TextToSpeech', 'Qt6Help', 'Qt6HelpComponents', 'Qt6Designer',
    'Qt6HttpServer', 'Qt6WebSockets', 'Qt6RemoteObjects', 'Qt6Scxml',
    'Qt6Test', 'Qt6SvgWidgets',
)
a.binaries = [b for b in a.binaries
              if not os.path.basename(b[0]).startswith(_DROP_PREFIXES)]

pyz = PYZ(a.pure)

# --- ONEFILE: всё в одном InstallCenter.exe ---
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='InstallCenter',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(proj, 'app.ico'),
)