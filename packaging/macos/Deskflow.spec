# PyInstaller spec for Deskflow.app. Use build.sh.
import os
from pathlib import Path

ROOT = Path(SPECPATH).parents[1]

a = Analysis(
    [str(ROOT / "run_deskflow.pyw")],
    pathex=[str(ROOT)],
    datas=[(str(ROOT / "deskflow" / "assets"), "deskflow/assets")],
    hiddenimports=["deskflow.macos"],
    excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtPdf"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, exclude_binaries=True, name="Deskflow", console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="Deskflow")
app = BUNDLE(
    coll,
    name="Deskflow.app",
    icon=os.environ["DESKFLOW_ICNS"],
    bundle_identifier="io.github.istvan-kadar-dr.deskflow",
    info_plist={
        "LSUIElement": True,  # menu bar only, no Dock icon
        "NSBluetoothAlwaysUsageDescription": "Deskflow uses Bluetooth to read and change the height of your desk.",
        "NSHighResolutionCapable": True,
    },
)
