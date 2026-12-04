"""Render Deskflow's app icon to a multi-size .ico file: make_ico.py OUTPUT.ico"""
import io
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from PIL import Image  # noqa: E402
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

from deskflow import icons  # noqa: E402

app = QGuiApplication([])
# Same artwork as the macOS icon: a white standing desk on a teal rounded square.
body = ('<rect x="1" y="1" width="22" height="22" rx="5" fill="#1D9E75"/>'
        '<g transform="translate(4.2 4.2) scale(0.65)">' + icons._STAND.format(c="#ffffff") + "</g>")
img = QImage(256, 256, QImage.Format.Format_ARGB32)
img.fill(Qt.GlobalColor.transparent)
p = QPainter(img)
p.setRenderHint(QPainter.RenderHint.Antialiasing)
QSvgRenderer(QByteArray(icons._svg(body))).render(p, QRectF(0, 0, 256, 256))
p.end()

buf = QBuffer()
buf.open(QIODevice.OpenModeFlag.WriteOnly)
img.save(buf, "PNG")
png = Image.open(io.BytesIO(bytes(buf.data())))
png.save(sys.argv[1], sizes=[(16, 16), (20, 20), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64), (128, 128),
                             (256, 256)])
print(f"Wrote {sys.argv[1]}")
