"""Render Deskflow's app icon to an .icns file: make_icns.py OUTPUT.icns"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from PySide6.QtCore import QByteArray, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

from deskflow import icons  # noqa: E402

app = QGuiApplication([])
body = ('<rect x="2.4" y="2.4" width="19.2" height="19.2" rx="4.4" fill="#1D9E75"/>'
        '<g transform="translate(5.4 5.4) scale(0.55)">' + icons._STAND.format(c="#ffffff") + "</g>")
with tempfile.TemporaryDirectory() as tmp:
    iconset = Path(tmp) / "Deskflow.iconset"
    iconset.mkdir()
    for size in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            px = size * scale
            img = QImage(px, px, QImage.Format.Format_ARGB32)
            img.fill(Qt.GlobalColor.transparent)
            p = QPainter(img)
            QSvgRenderer(QByteArray(icons._svg(body))).render(p, QRectF(0, 0, px, px))
            p.end()
            img.save(str(iconset / f"icon_{size}x{size}{'@2x' if scale == 2 else ''}.png"))
    subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", sys.argv[1]], check=True)
