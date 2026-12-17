# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['install_center_gui.py'],
    pathex=[],
    binaries=[],
    datas=[('app.ico', '.'), ('icon64.png', '.'), ('settings_icon.png', '.'), ('yandex_browser.png', '.'), ('BEHRINGER_2902_X64_2.8.40.zip', '.'), ('ChromeSetup.exe', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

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
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version='file_version_info.txt',
    icon=['app.ico'],
)
