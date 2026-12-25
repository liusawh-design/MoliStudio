from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QWidget

MINT = "#ba9dff"
STYLES = """
QWidget {color:#e4e8ef;font-family:"Segoe UI","Microsoft YaHei UI","Yu Gothic UI","Malgun Gothic","Nirmala UI","Leelawadee UI",sans-serif;font-size:13px;}
QMainWindow,QDialog,QMessageBox {background:#101117;}
QFrame#panel,QWidget#panel,QScrollArea,QScrollArea>QWidget>QWidget{background:#191a23;border:none;}
#rail{background:#171820;} #header{background:#171820;border-bottom:1px solid #282936;}
#footer{background:#171820;border-top:1px solid #31353c;}
#sep{background:#303040;} #dark{background:#101117;}
QLabel{background:transparent;} QLabel#muted{color:#a3a5b9;font-size:12px;}
QLabel#title{font-size:15px;font-weight:650;color:#f2f4f8;}
QLabel#logo{font-size:20px;font-weight:700;color:#fafafa;}
QLabel#small{font-size:11px;letter-spacing:1.3px;color:#a9b3c4;font-weight:bold;}
QLabel#accent{color:#c1acff;font-weight:600;}
QLabel#time{font:13px "Consolas";color:#c5cedb;}
QPushButton,QComboBox,QSpinBox{background:#22232e;border:1px solid #353644;padding:6px 11px;border-radius:6px;min-height:19px;}
QPushButton:hover,QComboBox:hover,QSpinBox:hover{background:#323943;border-color:#586371;color:#ffffff;}
QPushButton:pressed{background:#3a2f56;}
QPushButton#cta{background:#ba9dff;color:#201637;font-size:14px;font-weight:bold;border:0;padding:8px 17px;}
QPushButton#cta:hover{background:#d0bcff;} QPushButton#cta:pressed{background:#957af2;}
QPushButton#danger{color:#ffc6c1;background:#522f34;border-color:#a86965;}
QPushButton#ghost{color:#b2bbca;background:transparent;border:0;padding:5px 8px;}
QPushButton#ghost:hover{background:#323943;color:white;}
QPushButton#seg{background:#22262d;color:#aeb6c5;border:0;padding:4px 10px;}
QPushButton#seg:hover{background:#303740;color:white;}
QPushButton#seg:checked{background:#40335f;color:#dac6ff;font-weight:600;}
QPushButton#mode{text-align:left;padding:10px 11px;color:#cdd4e0;background:#20212c;}
QPushButton#mode:checked{background:#342b4d;border:1px solid #9679f2;color:#dac9ff;font-weight:600;}
QPushButton:disabled,QPushButton#cta:disabled,QPushButton#ghost:disabled{color:#828a95;background:#2b3038;border:0;}
QComboBox{padding-right:20px;} QComboBox::drop-down{border:none;width:22px;}
QAbstractItemView{background:#23272e;color:#dde5ec;selection-background-color:#45365e;outline:none;border:0;}
QListWidget{background:transparent;border:none;outline:none;}
QListWidget::item{border:1px solid transparent;border-radius:7px;margin:2px 0px;padding:0px;}
QListWidget::item:hover{background:#232830;}
QListWidget::item:selected{background:#312944;border-color:#7f67be;}
QScrollBar:vertical{background:transparent;width:6px;margin:0;}
QScrollBar::handle:vertical{background:#414854;border-radius:3px;min-height:28px;}
QScrollBar::sub-line:vertical,QScrollBar::add-line:vertical{height:0;}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:none;}
QSlider::groove:horizontal{height:4px;border-radius:2px;background:#38404b;}
QSlider::sub-page:horizontal{background:#ad93f9;border-radius:2px;}
QSlider::handle:horizontal{background:#c8b4ff;border-radius:7px;width:14px;margin:-5px 0;}
QProgressBar{background:#333945;border-radius:3px;height:5px;border:0;}
QProgressBar::chunk{background:#a585ff;border-radius:3px;}
QCheckBox{spacing:7px;} QCheckBox::indicator{width:16px;height:16px;}
QToolTip{background-color:#2b303a;color:#f5f6fa;border:1px solid #515963;padding:6px;}

QFrame#header,QFrame#footer{background:#181922;}
QFrame#rail{border-right:1px solid #2a2b37;}
QLabel#chip{font-size:11px;color:#cbc2ed;background:#2d293f;border-radius:7px;padding:4px 8px;font-weight:600;}
QLabel#number{color:#c2b1ff;font-size:12px;padding:2px 8px;background:#352d4c;border-radius:6px;}
QLabel#brand{color:#f7f5ff;font-size:19px;font-weight:700;}
QLabel#sub{font-size:12px;color:#a6a7bb;}
QLabel#subhead{font-size:13px;font-weight:600;color:#dfe0f1;}
QLabel#helptext{color:#c2badd;font-size:12px;}
QFrame#guidebox{background:#272439;border-radius:9px;}
QFrame#segbox{background:#11121a;border-radius:9px;}
QPushButton#seg{background:transparent;border:none;color:#a6a8bd;border-radius:6px;padding:5px 9px;}
QPushButton#seg:checked{background:#373248;color:#e6deff;}
QPushButton#seg:hover{color:white;background:#302b41}
QPushButton#mode{background:#22232e;border:1px solid #353542;border-radius:9px;padding:8px 9px;}
QPushButton#mode:hover{border-color:#8471bf;}
QPushButton#mode:checked{color:#e1d4ff;background:#342b4e;border:1px solid #9373ff;}
QPushButton#preview{background:#312946;border:1px solid #51416e;border-radius:7px;color:#d5c4ff;padding:5px 11px;font-weight:600;}
QPushButton#preview:hover{background:#43345e;}
QPushButton#ghost{padding:4px 6px;}
QPushButton#cta{border-radius:9px;padding:8px 17px;}
QPushButton#preview:disabled{color:#858499;background:#20212b;border-color:#2d2e3b;}
QPushButton#open{color:#d9ceff;border:1px solid #51426d;background:#312944;border-radius:8px;font-weight:600;}
QPushButton#open:hover{background:#42355d;}
QPushButton:focus,QComboBox:focus,QSpinBox:focus,QLineEdit:focus{border:1px solid #ad91ed;}
QLineEdit{background:#232431;border:1px solid #3b3b4b;color:white;border-radius:7px;padding:9px 12px;}
QPushButton#helpdot{color:#b2abc9;border:1px solid #575469;background:transparent;min-width:16px;max-width:16px;min-height:16px;max-height:16px;padding:0;border-radius:8px;font-weight:600;font-size:11px;}
QPushButton#helpdot:hover{color:white;background:#5c4785;}
QComboBox{min-height:22px;border-radius:7px;padding-left:10px;}
QComboBox QAbstractItemView::item{min-height:29px;padding:4px 8px;}
QSlider::handle:horizontal{border-radius:7px;width:14px;margin:-5px 0;}
QCheckBox::indicator{background:#20212b;border:1px solid #4b495b;border-radius:5px;}
QCheckBox::indicator:checked{background:#b69aff;border:4px solid #463666;width:10px;height:10px;}
QScrollArea{border:0;}
"""


def image(a):
    a = a.copy(order="C")
    return QImage(
        a.data, a.shape[1], a.shape[0], a.strides[0], QImage.Format_BGR888
    ).copy()


from art import flower, empty


class Scope(QWidget):
    importRequested = Signal()
    zoomed = Signal(float)

    def __init__(self):
        super().__init__()
        self.before = self.after = None
        self.ratio = 0.5
        self.zoom = 1.0
        self.pan = QPointF()
        self.drag = None
        self.view = 1
        self.words = lambda k: k
        self.setMouseTracking(True)
        self.setMinimumSize(240, 180)
        self.error = ""

    def showPair(self, a=None, b=None, error=""):
        self.before = a
        self.after = b
        self.error = error
        self.update()

    def scaleTo(self, value):
        self.zoom = max(1.0, min(8.0, value))
        if self.zoom <= 1:
            self.pan = QPointF()
        self.zoomed.emit(self.zoom)
        self.update()

    def wheelEvent(self, e):
        self.scaleTo(self.zoom * (1.25 if e.angleDelta().y() > 0 else 0.8))

    def mouseDoubleClickEvent(self, e):
        if self.before:
            self.scaleTo(1.0 if self.zoom > 1 else 2.0)

    def mousePressEvent(self, e):
        if not self.before:
            self.importRequested.emit()
            return
        if (
            self.view == 3
            or self.zoom > 1
            and (
                self.view != 1 or abs(e.position().x() - self.ratio * self.width()) > 20
            )
        ):
            self.drag = e.position()
            self.setCursor(Qt.ClosedHandCursor)
        elif self.view == 1:
            self.drag = "split"
            self.mouseMoveEvent(e)

    def mouseMoveEvent(self, e):
        if self.drag == "split":
            self.ratio = min(0.985, max(0.015, e.position().x() / self.width()))
            self.update()
        elif isinstance(self.drag, QPointF):
            self.pan += e.position() - self.drag
            self.drag = e.position()
            self.update()
        else:
            self.setCursor(
                Qt.PointingHandCursor
                if not self.before
                else Qt.SplitHCursor
                if self.view == 1
                and (
                    self.zoom <= 1
                    or abs(e.position().x() - self.ratio * self.width()) < 18
                )
                else Qt.OpenHandCursor
                if self.zoom > 1
                else Qt.ArrowCursor
            )

    def mouseReleaseEvent(self, e):
        self.drag = None

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        W = self.width()
        H = self.height()
        p.fillRect(self.rect(), QColor("#0b0c10"))

        def text(r, t, c="#e3eaf2", sz=13, bold=False):
            font = QFont("Microsoft YaHei UI")
            font.setPixelSize(sz)
            font.setBold(bold)
            p.setFont(font)
            p.setPen(QColor(c))
            p.drawText(r, Qt.AlignCenter, t)

        if not self.before:
            empty(self, p, W, H)
            p.end()
            return
        a = self.before
        fit = min(W / a.width(), H / a.height()) * self.zoom
        w, h = a.width() * fit, a.height() * fit
        mx = max(0, (w - W) / 2)
        my = max(0, (h - H) / 2)
        if self.view != 3:
            self.pan = QPointF(
                max(-mx, min(mx, self.pan.x())), max(-my, min(my, self.pan.y()))
            )
        r = QRectF((W - w) / 2, (H - h) / 2, w, h).translated(self.pan)
        if self.view == 3 and self.after:
            # Both viewports sample the exact same crop at the same zoom.
            pane = W / 2
            scale = max(pane / a.width(), H / a.height(), 1.0) * self.zoom
            sw, sh = a.width() * scale, a.height() * scale
            shiftx = min((sw - pane) / 2, max((pane - sw) / 2, self.pan.x()))
            shifty = min((sh - H) / 2, max((H - sh) / 2, self.pan.y()))
            self.pan = QPointF(shiftx, shifty)
            for i, img in enumerate([a, self.after]):
                p.save()
                p.setClipRect(QRectF(i * pane, 0, pane, H))
                p.drawImage(
                    QRectF(
                        i * pane + (pane - sw) / 2 + shiftx,
                        (H - sh) / 2 + shifty,
                        sw,
                        sh,
                    ),
                    img,
                )
                p.restore()
            p.setPen(QPen(QColor("#dfd4ff"), 2))
            p.drawLine(int(pane), 0, int(pane), H)
        else:
            p.drawImage(r, a)
        if self.after and self.view in (1, 2):
            xx = round(W * self.ratio) if self.view == 1 else 0
            p.save()
            p.setClipRect(xx, 0, W - xx, H)
            p.drawImage(r, self.after)
            p.restore()
            if self.view == 1:
                p.setPen(QPen(QColor("#e7dfff"), 1.5))
                p.drawLine(xx, 0, xx, H)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(MINT))
                p.drawEllipse(QPointF(xx, H / 2), 15, 15)
                p.setPen(QPen(QColor("#241747"), 2))
                for dx in [-1, 1]:
                    for dy in [-1, 1]:
                        p.drawLine(
                            QPointF(xx + dx * 8, H / 2),
                            QPointF(xx + dx * 4, H / 2 + dy * 4),
                        )
        for left in [True, False]:
            if (left and self.view == 2 and self.after) or (
                not left and (not self.after or self.view == 0)
            ):
                continue
            title = self.words("original" if left else "after")
            ww = min(W / 2 - 20, max(62, p.fontMetrics().horizontalAdvance(title) + 26))
            rr = QRectF(14 if left else W - ww - 14, 14, ww, 26)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(13, 17, 22, 207))
            p.drawRoundedRect(rr, 5, 5)
            text(rr, title, "#eef1f6" if left else MINT, 12, True)
        p.end()


from PySide6.QtWidgets import QComboBox, QSlider, QSpinBox


class Dropdown(QComboBox):
    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#c2ccda"), 1.5))
        x = 14 if self.isRightToLeft() else self.width() - 14
        y = self.height() // 2
        p.drawLine(x - 4, y - 2, x, y + 2)
        p.drawLine(x, y + 2, x + 4, y - 2)
        p.end()

    def wheelEvent(self, e):
        e.ignore()


class Amount(QSpinBox):
    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setPen(QColor("#c2ccda"))
        x = self.width() - 8
        for y, dy in [(10, 2), (self.height() - 10, -2)]:
            p.drawLine(x - 3, y + dy, x, y - dy)
            p.drawLine(x, y - dy, x + 3, y + dy)
        p.end()

    def wheelEvent(self, e):
        e.ignore()


class Strip(QSlider):
    def __init__(self):
        super().__init__(Qt.Horizontal)
        self.frames = []
        self.setFixedHeight(18)
        self.setCursor(Qt.PointingHandCursor)

    def set_frames(self, frames):
        self.frames = frames
        self.setFixedHeight(48 if frames else 18)
        self.update()

    def paintEvent(self, e):
        if not self.frames:
            return super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        w = self.width()
        h = self.height()
        for i, im in enumerate(self.frames):
            l = round(w * i / len(self.frames))
            r = round(w * (i + 1) / len(self.frames))
            p.drawImage(QRectF(l, 4, r - l - 2, h - 8), im)
        p.fillRect(0, 4, w, h - 8, QColor(0, 0, 0, 54))
        x = round((w - 4) * self.value() / max(1, self.maximum())) + 2
        p.fillRect(0, h - 4, x, 2, QColor(MINT))
        p.fillRect(x - 1, 1, 3, h - 2, QColor(MINT))
        p.fillRect(x - 4, 0, 9, 5, QColor(MINT))
        p.end()

    def mousePressEvent(self, e):
        self.setSliderDown(True)
        self.mouseMoveEvent(e)

    def mouseMoveEvent(self, e):
        if self.isSliderDown():
            self.setValue(
                round(e.position().x() / max(1, self.width() - 1) * self.maximum())
            )

    def mouseReleaseEvent(self, e):
        self.setSliderDown(False)
