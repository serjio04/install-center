# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec для Install Center (PySide6 + QML).

Пакует: main.py, backend, core/, qml/ (как данные), assets/, иконки.
Qt-библиотеки, плагины и QML-модули (QtQuick, .Dialogs, .Layouts, .Window)
собираются хуками PySide6 автоматически.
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

# --- VC++ runtime -----------------------------------------------------------
# Qt6 (Core/Gui/Network/Qml) импортирует msvcp140.dll и concrt140.dll, но
# PyInstaller по умолчанию их НЕ кладёт (считает «системными»). На чистом
# Windows без VC++ Redistributable приложение не стартовало бы. Клаём явно.
_vc_binaries = []
_sys32 = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32')
# vcruntime140(.dll/_1) PyInstaller кладёт сам; явно добавляем только недостающие.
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

# --- вычистка неиспользуемых тяжёлых Qt-модулей -----------------------------
# PySide6-hook тащит все DLL подряд. Приложению нужны только QtQuick/Gui/Core/
# Qml/QuickDialogs (FileDialog). WebEngine (Chromium, ~195 МБ), Quick3D, Pdf,
# Charts и прочие не используются — удаляем, чтобы не раздувать сборку.
_DROP_PREFIXES = (
    'Qt6WebEngine', 'Qt6WebChannel', 'Qt6Pdf', 'Qt6Quick3D',
    'Qt6Charts', 'Qt6Graphs', 'Qt6GraphWidgets', 'Qt6DataVisualization',
    'Qt6Bluetooth', 'Qt6Nfc', 'Qt6Positioning', 'Qt6PositioningQuick',
    'Qt6Sensors', 'Qt6SensorsQuick', 'Qt6SerialPort', 'Qt6SpatialAudio',
    'Qt6TextToSpeech', 'Qt6Help', 'Qt6HelpComponents', 'Qt6Designer',
    'Qt6HttpServer', 'Qt6WebSockets', 'Qt6RemoteObjects', 'Qt6Scxml',
    'Qt6Test', 'Qt6SvgWidgets',
)
_before = len(a.binaries)
a.binaries = [b for b in a.binaries
              if not os.path.basename(b[0]).startswith(_DROP_PREFIXES)]

pyz = PYZ(a.pure)

# --- ONEDIR: exe в папке + _internal (быстрый старт, без распаковки) ---
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='InstallCenter',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(proj, 'app.ico'),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='InstallCenter',
)