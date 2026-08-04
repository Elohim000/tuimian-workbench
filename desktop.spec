# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

project = Path(SPECPATH)

a = Analysis(
    [str(project / "desktop.py")],
    pathex=[str(project / "backend")],
    binaries=[],
    datas=[
        (str(project / "frontend" / "dist"), "frontend_dist"),
        (str(project / "licenses"), "licenses"),
    ],
    # pywebview imports its Windows backends dynamically. Keep both the
    # WebView2 and WinForms paths plus Pythonnet/CLR in the frozen bundle.
    hiddenimports=[
        "webview.platforms.edgechromium",
        "webview.platforms.winforms",
        "pythonnet",
        "clr",
        "clr_loader",
    ],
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
    [],
    exclude_binaries=True,
    name="推免申请工作台",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon=str(project / "assets" / "app-icon.ico"),
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="推免申请工作台",
)
