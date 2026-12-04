# PyInstaller spec for Deskflow.exe (a folder with Deskflow.exe and its files). Use build.ps1.
import os
from pathlib import Path

ROOT = Path(SPECPATH).parents[1]

a = Analysis(
    [str(ROOT / "run_deskflow.pyw")],
    pathex=[str(ROOT)],
    datas=[(str(ROOT / "deskflow" / "assets"), "deskflow/assets"), (str(ROOT / "LICENSE"), ".")],
    hiddenimports=["deskflow.power_events", "bleak.backends.winrt.client", "bleak.backends.winrt.scanner"],
    excludes=["tkinter", "PIL", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtQml",
              "PySide6.QtQuick", "PySide6.QtPdf", "PySide6.Qt3DCore", "PySide6.QtMultimedia"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, exclude_binaries=True, name="Deskflow",
    console=False,  # a tray app: no console window
    icon=os.environ["DESKFLOW_ICO"],
    version=os.environ.get("DESKFLOW_VERSION_FILE"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="Deskflow")
