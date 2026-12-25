"""Small vector controls and a procedural illustration for the empty viewer."""

import math, random
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (
    QPainter,
    QPen,
    QPainterPath,
    QPixmap,
    QIcon,
    QColor,
    QLinearGradient,
    QRadialGradient,
    QFont,
)
from PySide6.QtSvg import QSvgRenderer

paths = {
    "film": "M3 5Q3 3 5 3H19Q21 3 21 5V19Q21 21 19 21H5Q3 21 3 19Z M7 3V21M17 3V21M3 9H7M17 9H21M3 15H7M17 15H21M7 12H17",
    "folder": "M2 7V5Q2 4 4 4H9L11 7H20Q22 7 22 9V18Q22 20 20 20H4Q2 20 2 18Z M2 10H22",
    "plus": "M12 4V20M4 12H20",
    "globe": "M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12M2 12H22M12 2C6 7 6 17 12 22C18 17 18 7 12 2",
    "help": "M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12M9 9C9 5 16 5 15 9C15 11 12 11 12 14M12 17v.4",
    "out": "M14 3H21V10M21 3L11 13M10 4H5Q3 4 3 6V19Q3 21 5 21H18Q20 21 20 19V14",
    "reset": "M4 10A8.5 8.5 0 1 1 5 17M3 4V10H9",
    "trash": "M3 6H21M9 6V3H15V6M6 6L7 20Q7 21 9 21H15Q17 21 17 20L18 6M10 10V17M14 10V17",
    "remove": "M5 12H19",
    "left": "M6 5V19M18 5L9 12L18 19Z",
    "right": "M18 5V19M6 5L15 12L6 19Z",
    "fit": "M3 9V4H9M21 9V4H15M3 15V20H9M21 15V20H15",
    "play": "M7 4L20 12L7 20Z",
    "eye": "M2 12Q12 -4 22 12Q12 28 2 12ZM15 12A3 3 0 1 1 9 12A3 3 0 1 1 15 12",
    "export": "M12 16V2M7 7L12 2L17 7M3 14V19Q3 21 5 21H19Q21 21 21 19V14",
    "log": "M4 9A9 9 0 1 1 4 16M3 4V10H9M12 7V12L16 15",
    "magic": "M10 3Q11 11 19 12Q11 13 10 21Q9 13 1 12Q9 11 10 3ZM19 2V8M16 5H22M19 17V21M17 19H21",
    "sliders": "M3 6H8M12 6H21M3 18H14M18 18H21M8 3H12V9H8ZM14 15H18V21H14Z",
    "chip": "M5 5H19V19H5ZM9 9H15V15H9ZM9 2V5M15 2V5M9 19V22M15 19V22M2 9H5M2 15H5M19 9H22M19 15H22",
    "stack": "M12 3L22 8L12 13L2 8ZM2 12L12 17L22 12M2 16L12 21L22 16",
    "wave": "M2 8Q4 4 8 8T14 8T22 8M2 13Q4 9 8 13T14 13T22 13M2 18Q4 14 8 18T14 18T22 18",
    "sharp": "M3 20L12 4L21 20ZM12 4V20M12 11L17 20",
    "camera": "M3 7Q3 5 5 5H14Q16 5 16 7V17Q16 19 14 19H5Q3 19 3 17ZM16 10L22 7V17L16 14",
    "split": "M3 5H21V19H3ZM12 2V22",
    "cancel": "M6 6L18 18M6 18L18 6",
    "info": "M12 11V17M12 7V7.4M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12",
}


def icon(name, color="#c0bfd3", size=18):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{paths[name]}" stroke="{color}" fill="none" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    pm = QPixmap(size * 2, size * 2)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    QSvgRenderer(svg.encode()).render(p)
    p.end()
    pm.setDevicePixelRatio(2)
    return QIcon(pm)


def flower(size=48):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(size / 2, size / 2)
    p.scale(size / 48, size / 48)
    p.setPen(Qt.NoPen)
    for n in range(7):
        a = QPainterPath(QPointF(0, -2))
        a.cubicTo(-12, -8, -5, -22, 1, -23)
        a.cubicTo(8, -19, 11, -9, 0, -2)
        g = QLinearGradient(0, -22, 3, -4)
        g.setColorAt(0, QColor("#f1ddff"))
        g.setColorAt(0.6, QColor("#ad8cff"))
        g.setColorAt(1, QColor("#7142da"))
        p.fillPath(a, g)
        p.rotate(360 / 7)
    p.setBrush(QColor("#fff3cd"))
    p.drawEllipse(QPointF(0, 0), 3, 3)
    p.end()
    return pm


def landscape(w, h):
    pm = QPixmap(w, h)
    pm.fill(QColor("#121424"))
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    rng = random.Random(178)
    sky = QLinearGradient(0, 0, 0, h)
    for stop, col in [
        (0, "#111322"),
        (0.42, "#23213e"),
        (0.66, "#534075"),
        (0.79, "#c685a2"),
        (1, "#30254c"),
    ]:
        sky.setColorAt(stop, QColor(col))
    p.fillRect(pm.rect(), sky)
    x = w * 0.73
    y = h * 0.746
    r = min(w, h) * 0.075
    glow = QRadialGradient(x, y, r * 5)
    glow.setColorAt(0, QColor(255, 191, 155, 212))
    glow.setColorAt(0.38, QColor(255, 146, 162, 104))
    glow.setColorAt(1, QColor(200, 102, 173, 0))
    p.fillRect(pm.rect(), glow)
    for _ in range(int(w * h / 1400)):
        c = QColor(224, 213, 255, rng.randint(25, 142))
        p.setBrush(c)
        radius = rng.choice([0.45, 0.55, 0.7, 1.0])
        p.drawEllipse(
            QPointF(rng.random() * w, rng.random() * h * 0.66), radius, radius
        )
    p.setBrush(QColor("#ffe0c5"))
    p.drawEllipse(QPointF(x, y), r, r)
    for i in range(28):
        cx = rng.random() * w
        cy = h * rng.uniform(0.59, 0.79)
        p.setBrush(QColor(255, 206, 228, rng.randrange(4, 28)))
        p.drawEllipse(
            QPointF(cx, cy), rng.uniform(0.02, 0.18) * w, rng.uniform(0.0007, 0.002) * h
        )
    ranks = [
        (
            [
                0.61,
                0.57,
                0.66,
                0.6,
                0.65,
                0.74,
                0.66,
                0.72,
                0.76,
                0.81,
                0.795,
                0.73,
                0.71,
                0.62,
                0.54,
            ],
            "#69517e",
            "#b985a0",
        ),
        (
            [
                0.48,
                0.56,
                0.54,
                0.66,
                0.73,
                0.75,
                0.79,
                0.76,
                0.8,
                0.83,
                0.86,
                0.81,
                0.72,
                0.74,
                0.68,
            ],
            "#413965",
            "#80628b",
        ),
        (
            [
                0.59,
                0.63,
                0.7,
                0.67,
                0.75,
                0.81,
                0.85,
                0.83,
                0.87,
                0.89,
                0.86,
                0.77,
                0.75,
                0.67,
                0.62,
            ],
            "#312a53",
            "#554165",
        ),
        (
            [
                0.67,
                0.7,
                0.77,
                0.82,
                0.86,
                0.865,
                0.91,
                0.925,
                0.934,
                0.89,
                0.83,
                0.84,
                0.8,
                0.77,
                0.74,
            ],
            "#23203d",
            "#342b4b",
        ),
        (
            [
                0.78,
                0.8,
                0.85,
                0.855,
                0.9,
                0.925,
                0.96,
                0.98,
                0.955,
                0.95,
                0.92,
                0.87,
                0.84,
                0.82,
                0.78,
            ],
            "#17182c",
            "#191929",
        ),
    ]
    for k, (heights, a, b) in enumerate(ranks):
        path = QPainterPath(QPointF(0, h))
        for i in range(w):
            z = (len(heights) - 1) * i / w
            j = int(z)
            y = h * (heights[j] + (heights[j + 1] - heights[j]) * (z - j))
            y += (
                sum(
                    math.sin(i * f + k * 11) * amount
                    for f, amount in (
                        (0.043, 2),
                        (0.137, 1.4),
                        (0.24, 0.7),
                        (0.72, 0.51),
                    )
                )
                + rng.random() * 1.6
            )
            path.lineTo(i, y)
        path.lineTo(w, h)
        path.closeSubpath()
        grad = QLinearGradient(0, h * (min(heights)), 0, h)
        grad.setColorAt(0, QColor(a))
        grad.setColorAt(1, QColor(b))
        p.fillPath(path, grad)
    p.end()
    return pm


def empty(scope, p, w, h):
    if getattr(scope, "backsize", None) != (w, h):
        scope.backsize = (w, h)
        scope.background = landscape(w, h)
    p.drawPixmap(0, 0, scope.background)
    x, y = w / 2, h * 0.38
    p.setPen(QPen(QColor(233, 216, 255, 80), 1))
    p.setBrush(QColor(175, 148, 255, 32))
    if h > 245:
        p.drawRoundedRect(QRectF(x - 31, y - 49, 62, 62), 18, 18)
        icon("export", "#e0d3ff", 30).paint(p, int(x - 15), int(y - 34), 30, 30)
    font = p.font()
    font.setPixelSize(19 if w > 500 else 15)
    font.setWeight(QFont.DemiBold)
    p.setFont(font)
    p.setPen(QColor("#fcfaff"))
    p.drawText(
        QRectF(14, y + 21, w - 28, 38),
        Qt.AlignCenter | Qt.TextWordWrap,
        scope.error or scope.words("drop"),
    )
    if h > 300:
        font.setWeight(QFont.Medium)
        font.setPixelSize(11)
        p.setFont(font)
        p.setPen(QColor("#d5cfe6"))
        p.drawText(
            QRectF(0, y + 59, w, 24),
            Qt.AlignCenter,
            "MP4     ·     MOV     ·     MKV     ·     AVI     ·     WEBM",
        )
