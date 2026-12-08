"""Draws the app icon (a volume knob on a teal tile) and writes app.ico and app.png.

Run:  .venv\\Scripts\\python.exe tools\\make_icon.py
"""
import math
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QGuiApplication, QImage, QLinearGradient,
                           QPainter, QPainterPath, QPen, QRadialGradient)

OUT = Path(__file__).resolve().parent.parent / "avr_remote" / "ui" / "icons"
SIZES = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]

START = 225.0      # knob arc starts bottom left (Qt angles: counter-clockwise from 3 o'clock)
SWEEP = -270.0     # and runs clockwise to bottom right
LEVEL = 0.68       # how far the ring is filled


def render(size: int) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = float(size)
    small = size <= 24

    # tile
    m = s * 0.02
    tile = QRectF(m, m, s - 2 * m, s - 2 * m)
    rad = s * 0.22
    g = QLinearGradient(tile.topLeft(), tile.bottomRight())
    g.setColorAt(0.0, QColor("#22c3d6"))
    g.setColorAt(0.45, QColor("#0f6f95"))
    g.setColorAt(1.0, QColor("#0a1c2e"))
    path = QPainterPath()
    path.addRoundedRect(tile, rad, rad)
    p.fillPath(path, QBrush(g))
    if not small:
        # soft top highlight
        hl = QLinearGradient(0, tile.top(), 0, tile.top() + s * 0.5)
        hl.setColorAt(0, QColor(255, 255, 255, 46))
        hl.setColorAt(1, QColor(255, 255, 255, 0))
        p.fillPath(path, QBrush(hl))
        p.setPen(QPen(QColor(255, 255, 255, 40), max(1.0, s / 128)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

    c = QPointF(s / 2, s / 2 + s * 0.015)

    # ring: dim track + bright level arc
    ring_r = s * (0.335 if not small else 0.36)
    ring_w = s * (0.075 if not small else 0.1)
    ring = QRectF(c.x() - ring_r, c.y() - ring_r, 2 * ring_r, 2 * ring_r)
    pen = QPen(QColor(4, 18, 28, 150), ring_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawArc(ring, int(START * 16), int(SWEEP * 16))
    cg = QConicalGradient(c, START)
    cg.setColorAt(0.0, QColor("#ffffff"))
    cg.setColorAt(0.5, QColor("#9ff3ff"))
    cg.setColorAt(1.0, QColor("#ffffff"))
    pen = QPen(QBrush(cg), ring_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawArc(ring, int(START * 16), int(SWEEP * LEVEL * 16))

    # knob
    k_r = s * (0.235 if not small else 0.2)
    rg = QRadialGradient(QPointF(c.x() - k_r * 0.35, c.y() - k_r * 0.45), k_r * 1.6)
    rg.setColorAt(0.0, QColor("#3a4654"))
    rg.setColorAt(0.55, QColor("#161c24"))
    rg.setColorAt(1.0, QColor("#0a0e13"))
    p.setPen(Qt.PenStyle.NoPen)
    if not small:
        # drop shadow
        p.setBrush(QColor(0, 0, 0, 70))
        p.drawEllipse(QPointF(c.x(), c.y() + s * 0.02), k_r * 1.04, k_r * 1.04)
    p.setBrush(QBrush(rg))
    p.drawEllipse(c, k_r, k_r)
    if not small:
        p.setPen(QPen(QColor(255, 255, 255, 38), max(1.0, s / 160)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(c, k_r, k_r)

    # indicator dot on the knob, pointing at the end of the level arc
    a = math.radians(START + SWEEP * LEVEL)
    d = k_r * 0.6
    dot = QPointF(c.x() + d * math.cos(a), c.y() - d * math.sin(a))
    dr = max(1.2, k_r * 0.17)
    glow = QRadialGradient(dot, dr * 2.6)
    glow.setColorAt(0, QColor(34, 195, 214, 160))
    glow.setColorAt(1, QColor(34, 195, 214, 0))
    p.setPen(Qt.PenStyle.NoPen)
    if not small:
        p.setBrush(QBrush(glow))
        p.drawEllipse(dot, dr * 2.6, dr * 2.6)
    p.setBrush(QColor("#5fe6f5"))
    p.drawEllipse(dot, dr, dr)
    p.end()
    return img


def png_bytes(img: QImage) -> bytes:
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    buf.close()
    return bytes(ba)


def write_ico(path: Path, images: list[QImage]) -> None:
    blobs = [png_bytes(i) for i in images]
    head = struct.pack("<HHH", 0, 1, len(blobs))
    offset = 6 + 16 * len(blobs)
    entries = b""
    for img, blob in zip(images, blobs):
        w = img.width()
        entries += struct.pack("<BBBBHHII", 0 if w >= 256 else w, 0 if w >= 256 else w, 0, 0, 1, 32,
                               len(blob), offset)
        offset += len(blob)
    path.write_bytes(head + entries + b"".join(blobs))


def main() -> None:
    app = QGuiApplication(sys.argv)  # noqa: F841  (needed for QPainter on images)
    OUT.mkdir(parents=True, exist_ok=True)
    images = [render(n) for n in SIZES]
    write_ico(OUT / "app.ico", images)
    render(512).save(str(OUT / "app.png"))
    print("written:", OUT / "app.ico", OUT / "app.png")


if __name__ == "__main__":
    main()
