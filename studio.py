"""茉莉 • 本地增强工作台"""

import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import video
import stack
from model import LocalModel
from PySide6.QtCore import QLocale
from PySide6.QtWidgets import QGridLayout, QDialog, QLineEdit, QListView, QWidget
from art import icon
import json, html, hardware

catalog = json.loads(
    (Path(__file__).resolve().parent / "languages.json").read_text(encoding="utf8")
)
LANGS = catalog["names"]
DATA = catalog["data"]


def glyph(name, color="#b4b5cb", sz=18):
    w = label()
    w.setPixmap(icon(name, color, sz).pixmap(sz, sz))
    return w


from PySide6.QtCore import QObject, QSettings, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
)
from visual import STYLES, Amount, Dropdown, Scope, Strip, flower, image

BASE = (
    Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
)
FORMATS = "*.mov *.mp4 *.mkv *.avi *.webm *.m4v *.mts *.m2ts *.mpg *.mpeg *.mxf *.ts"


def clock(sec):
    sec = max(0, sec)
    n = int(sec)
    return (
        f"{n // 3600:02}:" if n >= 3600 else ""
    ) + f"{n // 60 % 60:02}:{n % 60:02}.{int(sec * 1000) % 1000:03}"


def label(t="", name=""):
    a = QLabel(t)
    a.setObjectName(name)
    a.setTextFormat(Qt.PlainText)
    return a


def button(t, action=None, name="", tip=""):
    b = QPushButton(t)
    b.setObjectName(name)
    b.setCursor(Qt.PointingHandCursor)
    b.setToolTip(tip)
    if action:
        b.clicked.connect(lambda checked=False: action())
    return b


def combo(options):
    c = Dropdown()
    for title, value in options:
        c.addItem(title, value)
    c.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    c.setMinimumWidth(82)
    return c


def box(vertical=True, margin=0, space=8, name=""):
    w = QFrame()
    w.setObjectName(name)
    lay = (QVBoxLayout if vertical else QHBoxLayout)(w)
    lay.setContentsMargins(*((margin,) * 4 if isinstance(margin, int) else margin))
    lay.setSpacing(space)
    return w, lay


def add(l, *items):
    for w in items:
        if w is None:
            l.addStretch()
        elif isinstance(w, int):
            l.addSpacing(w)
        elif isinstance(w, tuple):
            l.addWidget(*w)
        else:
            l.addWidget(w)


def row(*items, space=8):
    f, l = box(False, space=space)
    add(l, *items)
    return f


def line():
    w = QFrame()
    w.setObjectName("sep")
    w.setFixedHeight(1)
    return w


def elide(lbl, t, maxwidth):
    lbl.setText(lbl.fontMetrics().elidedText(t, Qt.ElideMiddle, max(30, maxwidth)))
    lbl.setToolTip(t)


class Signals(QObject):
    meta = Signal(str, object, object)
    pair = Signal(int, object, object, str, str)
    event = Signal(str, object)
    strip = Signal(str, object)


class Studio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("茉莉增强大师   ·   Moli Studio")
        self.setMinimumSize(1000, 610)
        self.setAcceptDrops(True)
        sz = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1520, int(sz.width() * 0.91)), min(920, int(sz.height() * 0.9)))
        self.setWindowIcon(QIcon(flower(128)))
        self.settings = QSettings("MoliStudio", "World")
        self.folder = self.settings.value("folder", "", str)
        self.bus = Signals()
        self.pool = ThreadPoolExecutor(1)
        self.scan = ThreadPoolExecutor(2)
        self.killed = threading.Event()
        self.items = {}
        self.busy = False
        self.closing = False
        self.token = 0
        self.cached = None
        self.preview_future = None
        self.meta = {}
        self.thumbs = {}
        self.last = None
        self.outs = {}
        self.logs = []
        self.rowLabels = {}
        self.wait = QTimer(self)
        self.wait.setSingleShot(True)
        self.wait.timeout.connect(self.preview)
        self.strip_key = None
        self.bus.strip.connect(self.receive_strip)
        self.bus.meta.connect(self.loaded)
        self.bus.pair.connect(self.display)
        self.bus.event.connect(self.on_event)
        self.adaps = hardware.cards()
        self.nr, self.canflash = hardware.layers(BASE, self.adaps)
        self.i18n = []
        self.lang = self.settings.value("language", "", str)
        if self.lang not in LANGS:
            syslang = QLocale.system().name()
            self.lang = (
                "zh-TW"
                if syslang in ("zh_TW", "zh_HK", "zh_MO")
                else syslang.split("_")[0]
            )
            if self.lang not in LANGS:
                self.lang = "en"
        self.userLanguage = combo(list((v, k) for k, v in LANGS.items()))
        self.userLanguage.setCurrentIndex(self.userLanguage.findData(self.lang))
        self.userLanguage.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.userLanguage.setFixedWidth(160)
        self.userLanguage.setMaxVisibleItems(14)
        self.userLanguage.setView(QListView())
        self.userLanguage.view().setMinimumWidth(205)
        self.userLanguage.setLayoutDirection(Qt.LeftToRight)
        self.track(self.userLanguage, None, "languageInfo")
        win, page = box(space=0)
        self.setCentralWidget(win)
        top, bar = box(False, (20, 10, 18, 10), 11, "header")
        top.setFixedHeight(68)
        logo = label()
        logo.setPixmap(
            flower(76).scaled(38, 38, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )
        self.brand = label("Moli Studio", "brand")
        self.advanced = self.btn("pro", self.magnify, "split", "seg", "proInfo")
        self.advanced.setCheckable(True)
        self.helpBtn = self.btn("guide", self.help, "help", "ghost", "guideInfo")
        self.chip = label("", "sub")
        self.chip.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.chipIcon = glyph("chip", "#b69bed")
        add(
            bar,
            logo,
            self.brand,
            label("  /  WORLD  ", "small"),
            16,
            self.chipIcon,
            (self.chip, 1),
            self.advanced,
            self.helpBtn,
            5,
            glyph("globe"),
            self.userLanguage,
        )
        body, mid = box(False, space=0)
        self.left, col = box(True, (15, 18, 15, 12), 12, "rail")
        self.count = label("0", "number")
        self.clearBtn = self.btn(
            "clear", self.clear, "trash", "ghost", "clearInfo", True
        )
        self.openBtn = self.btn("open", self.browse, "plus", "open", "openInfo")
        self.openFolder = self.btn(
            "folder", self.pick_folder, "folder", "", "folderInfo", True
        )
        self.openBtn.setMinimumHeight(38)
        self.openFolder.setFixedSize(39, 38)
        self.list = QListWidget()
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.list.currentRowChanged.connect(self.select)
        self.empty, ec = box(True, (0, 20, 0, 0), 12)
        ic = glyph("film", "#636177", 32)
        ic.setAlignment(Qt.AlignCenter)
        msg = self.lab("empty", "muted")
        msg.setWordWrap(True)
        msg.setAlignment(Qt.AlignCenter)
        add(ec, ic, msg)
        self.el = self.lab("safe", "muted")
        self.el.setWordWrap(True)
        self.removeBtn = self.btn(
            "remove", self.remove, "remove", "ghost", "removeInfo", True
        )
        self.library = self.lab("media", "title")
        add(
            col,
            row(self.library, self.count, None, self.clearBtn),
            row((self.openBtn, 1), self.openFolder),
            self.empty,
            (self.list, 1),
            line(),
            row((self.el, 1), self.removeBtn),
        )
        center, can = box(True, (18, 15, 18, 14), 12, "dark")
        self.file = label("", "title")
        self.file.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.views = QButtonGroup(self)
        tabs, ts = box(False, 3, 2, "segbox")
        for i, key in enumerate(["original", "compare", "after"]):
            b = self.btn(key, None, None, "seg", key + "Info")
            b.setCheckable(True)
            self.views.addButton(b, i)
            ts.addWidget(b)
        self.views.button(1).setChecked(True)
        self.views.idClicked.connect(self.set_view)
        self.scope = Scope()
        self.scope.words = self.t
        self.scope.importRequested.connect(self.browse)
        self.track(self.scope, None, "compareInfo")
        self.zoom = self.btn("fit", self.fit_all, "fit", "ghost", "fitInfo", True)
        self.scope.zoomed.connect(
            lambda z: (
                self.zoom.setFixedWidth(34 if z == 1 else 76),
                self.zoom.setText("" if z == 1 else f"{z:.2g}×"),
            )
        )
        self.info = label("", "muted")
        self.info.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.time = label("00:00.000   /   00:00.000", "time")
        self.seek = Strip()
        self.seek.setRange(0, 0)
        self.track(self.seek, None, "timelineInfo")
        self.seek.setLayoutDirection(Qt.LeftToRight)
        self.seek.valueChanged.connect(self.seek_changed)
        self.seek.sliderReleased.connect(lambda: self.schedule(30))
        self.frameNo = label("", "muted")
        self.viewOutput = self.btn(
            "watch", self.play_out, "out", "ghost", "playInfo", True
        )
        self.source = self.btn(
            "play", self.play_source, "play", "ghost", "playInfo", True
        )
        self.tryBtn = self.btn(
            "preview", lambda: self.preview(True), "eye", "preview", "previewInfo"
        )
        self.result = label("", "muted")
        self.result.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.transport = row(
            self.btn(
                "first", lambda: self.step(-1), "left", "ghost", "timelineInfo", True
            ),
            self.source,
            self.btn(
                "next", lambda: self.step(1), "right", "ghost", "timelineInfo", True
            ),
            self.time,
            None,
            self.frameNo,
            space=4,
        )
        self.transport.setLayoutDirection(Qt.LeftToRight)
        add(
            can,
            row((self.file, 1), tabs, self.zoom),
            (self.scope, 1),
            row((self.info, 1), self.tryBtn),
            self.seek,
            self.transport,
            row((self.result, 1), self.viewOutput),
        )
        self.right, side = box(True, (0, 15, 0, 12), 13, "panel")
        add(mid, self.left, (center, 1), self.right)
        self.resetBtn = self.btn(
            "reset", self.reset, "reset", "ghost", "resetInfo", True
        )
        self.panelTabs = QButtonGroup(self)
        sub, tl = box(False, 3, 2, "segbox")
        for i, key in enumerate(("enhance", "output")):
            b = self.btn(
                key,
                None,
                ["magic", "sliders"][i],
                "seg",
                ["modelInfo", "outputInfo"][i],
            )
            b.setCheckable(True)
            self.panelTabs.addButton(b, i)
            tl.addWidget(b, 1)
        self.panelTabs.button(0).setChecked(True)
        self.panelTabs.idClicked.connect(self.pageChange)
        heading, hl = box(False, (15, 0, 14, 0), 7)
        add(hl, (sub, 1), self.resetBtn)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.params, form = box(True, (17, 3, 17, 8), 10, "panel")
        self.scroll.setWidget(self.params)
        self.controls, cl = box(True, space=12)
        self.pipeline = combo([("", "strict"), ("", "compat")])
        self.pipeline.model().item(0).setEnabled(self.nr)
        self.track(self.pipeline, None, "pathInfo")
        self.pathinfo = label("", "muted")
        self.pathinfo.setWordWrap(True)
        add(
            cl,
            self.topic("path", "pathInfo", "01"),
            self.pipeline,
            self.pathinfo,
            3,
            line(),
            self.topic("mode", "modelInfo", "02"),
        )
        self.modes = QButtonGroup(self)
        tiles = QWidget()
        grid = QGridLayout(tiles)
        grid.setSpacing(8)
        grid.setContentsMargins(0, 0, 0, 0)
        for j, (i, k, ic) in enumerate(
            [
                (3, "flash", "magic"),
                (2, "onnx", "stack"),
                (0, "natural", "wave"),
                (1, "detail", "sharp"),
            ]
        ):
            b = self.btn(k, None, ic, "mode", k + "Info")
            b.setCheckable(True)
            b.setMinimumHeight(46)
            b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            self.modes.addButton(b, i)
            grid.addWidget(b, j // 2, j % 2)
        self.modes.idClicked.connect(self.mode_changed)
        self.hint = label("", "helptext")
        self.hint.setWordWrap(True)
        callout, ch = box(False, (12, 11, 12, 11), 9, "guidebox")
        ch.addWidget(glyph("info", "#beabff", 16), 0, Qt.AlignTop)
        add(ch, (self.hint, 1))
        self.modelbox, ml = box(space=9)
        self.models = combo([])
        self.device = combo(
            [("", "auto")]
            + [(f"#{a['id']}   {a['name']}", "dml:" + str(a["id"])) for a in self.adaps]
            + [("CPU", "cpu")]
        )
        self.track(self.device, None, "deviceInfo")
        self.track(self.models, None, "chooseInfo")
        for p in sorted((BASE / "models").glob("*.onnx")):
            self.add_model(p)
        self.models.setCurrentIndex(0)
        saved = self.settings.value("model", "", str)
        if saved and Path(saved).is_file():
            self.add_model(Path(saved))
        add(
            ml,
            self.topic("modelFile", "chooseInfo"),
            row(
                (self.models, 1),
                self.btn("choose", self.choose_model, "folder", "", "chooseInfo", True),
            ),
            self.topic("device", "deviceInfo"),
            self.device,
        )
        self.strength = QSlider(Qt.Horizontal)
        self.strength.setRange(1, 100)
        self.track(self.strength, None, "intensityInfo")
        self.value = label("75%", "chip")
        add(
            cl,
            tiles,
            callout,
            self.modelbox,
            row((self.topic("intensity", "intensityInfo"), 1), self.value),
            self.strength,
        )
        self.clarity = QSlider(Qt.Horizontal)
        self.clarity.setRange(0, 100)
        self.clarityValue = label("60%", "chip")
        self.track(self.clarity, None, "clarityInfo")
        add(
            cl,
            row((self.topic("clarity", "clarityInfo"), 1), self.clarityValue),
            self.clarity,
        )
        self.basePreview = None
        self.redraw = QTimer(self)
        self.redraw.setSingleShot(True)
        self.redraw.timeout.connect(self.sharpenPreview)
        self.clarity.valueChanged.connect(self.clarity_change)
        self.outputpage, ol = box(True, space=12)
        self.size = combo(
            [
                ("", 0),
                ("720p   ·   HD", 720),
                ("1080p   ·   Full HD", 1080),
                ("2160p   ·   4K", 2160),
            ]
        )
        self.codec = combo(
            [
                ("H.264   /   MP4", "h264"),
                ("HEVC   /   MP4", "hevc"),
                ("ProRes HQ   /   MOV", "prores"),
            ]
        )
        self.rate = Amount()
        self.rate.setRange(1, 300)
        self.rate.setLayoutDirection(Qt.LeftToRight)
        self.rate.setFixedWidth(113)
        self.rate.setSuffix(" Mbps")
        self.gpu = QCheckBox()
        self.audio = QCheckBox()
        for obj, key in [
            (self.size, "size"),
            (self.codec, "codec"),
            (self.rate, "rate"),
            (self.gpu, "gpu"),
            (self.audio, "audio"),
        ]:
            self.track(obj, key if isinstance(obj, QCheckBox) else None, key + "Info")
        self.rateRow = row((self.topic("rate", "rateInfo"), 1), self.rate)
        self.codecHint = self.lab("codecInfo", "muted")
        self.codecHint.setWordWrap(True)
        info = self.lab("outputInfo", "muted")
        info.setWordWrap(True)
        add(
            ol,
            self.topic("size", "sizeInfo"),
            self.size,
            self.topic("codec", "codecInfo"),
            self.codec,
            self.codecHint,
            line(),
            self.rateRow,
            self.gpu,
            self.audio,
            line(),
            info,
        )
        self.outputpage.hide()
        add(form, self.controls, self.outputpage, None)
        summary, sl = box(True, (17, 0, 17, 2), 9)
        self.spec = label("", "muted")
        self.spec.setWordWrap(True)
        add(sl, line(), row(glyph("camera", "#9f8ec6"), (self.spec, 1)))
        add(side, heading, (self.scroll, 1), summary)
        self.strength.valueChanged.connect(self.changed)
        for c in (self.size, self.models, self.device):
            c.currentIndexChanged.connect(self.changed)
        self.pipeline.currentIndexChanged.connect(self.pipeline_change)
        self.codec.currentIndexChanged.connect(self.specs)
        foot, fl = box(False, (18, 12, 18, 12), 12, "footer")
        self.loc = self.btn("outdir", self.choose_out, "folder", "", "outdirInfo")
        self.locLbl = label("", "muted")
        self.locLbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.defaultLoc = self.btn(
            "restore", self.default_folder, "reset", "ghost", "outdirInfo", True
        )
        self.dest = self.btn("reveal", self.reveal, "out", "ghost", "outdirInfo", True)
        self.status = label("", "muted")
        self.status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.progress = QProgressBar()
        self.progress.setRange(0, 1000)
        self.progress.setValue(0)
        self.progress.setFixedHeight(5)
        self.progress.setTextVisible(False)
        self.track(self.progress, None, "statusInfo")
        pf, pl = box(space=6)
        add(pl, self.status, self.progress)
        self.exportBtn = self.btn("export", self.start, "export", "cta", "exportInfo")
        self.exportBtn.setMinimumWidth(165)
        self.exportBtn.setFixedHeight(43)
        self.stopBtn = self.btn("cancel", self.stop, "cancel", "danger", "cancelInfo")
        self.stopBtn.hide()
        self.logBtn = self.btn("log", self.report, "log", "ghost", "logInfo")
        add(
            fl,
            self.loc,
            (self.locLbl, 2),
            self.defaultLoc,
            self.dest,
            15,
            (pf, 3),
            self.logBtn,
            self.stopBtn,
            self.exportBtn,
        )
        add(page, top, (body, 1), foot)
        for seq, fn in [
            ("Ctrl+O", self.browse),
            ("Ctrl+Return", self.start),
            ("Delete", self.remove),
            ("Left", lambda: self.step(-1)),
            ("Right", lambda: self.step(1)),
            ("F1", self.help),
        ]:
            QShortcut(QKeySequence(seq), self).activated.connect(fn)
        self.userLanguage.currentIndexChanged.connect(self.localize)
        self.reset()
        self.localize()
        self.resizeEvent(None)

    def t(self, key):
        if key in ("flash", "onnx"):
            return {"flash": "FlashVSR 1.1", "onnx": "ONNX"}[key]
        return DATA[self.lang][key]

    def track(self, widget, key, tip=None, hidden=False):
        self.i18n.append((widget, key, tip, hidden))
        return widget

    def btn(self, k, fn, ic=None, sty="", tip=None, hide=False):
        b = button("", fn, sty)
        b.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        if ic:
            b.setIcon(
                icon(
                    ic,
                    "#251a3e"
                    if sty == "cta"
                    else "#c0a5ff"
                    if sty in ("mode", "open", "preview")
                    else "#c0bfd1",
                )
            )
        if hide:
            b.setFixedWidth(34)
        return self.track(b, k, tip, hide)

    def lab(self, k, sty=""):
        return self.track(label("", sty), k)

    def topic(self, key, tip, num=None):
        btn = self.btn(key, lambda: self.help(tip), None, "helpdot", tip, True)
        btn.setText("?")
        title = self.lab(key, "subhead")
        title.setWordWrap(True)
        return row(*([label(num, "number")] if num else []), title, btn, None, space=7)

    def pageChange(self, i):
        self.controls.setVisible(i == 0)
        self.outputpage.setVisible(i == 1)
        self.scroll.verticalScrollBar().setValue(0)

    def localize(self, *args):
        t = self.t
        self.lang = self.userLanguage.currentData()
        if args:
            self.settings.setValue("language", self.lang)
        self.setLayoutDirection(
            Qt.RightToLeft if self.lang in ("ar", "fa", "he", "ur") else Qt.LeftToRight
        )
        self.brand.setText(
            "茉莉 Studio" if self.lang.startswith("zh") else "Moli Studio"
        )
        self.setWindowTitle(self.brand.text() + "   /   World")
        for w, k, tip, hidden in self.i18n:
            if k:
                w.setAccessibleName(t(k))
                if not hidden:
                    w.setText(t(k))
            if tip:
                text = t(tip)
                desc = (
                    ("<b>" + html.escape(t(k)) + "</b><br>") if k else ""
                ) + html.escape(text)
                w.setToolTip('<div style="width:290px">' + desc + "</div>")
                w.setAccessibleDescription(text)
        self.pipeline.setItemText(0, "DLSS-NR   ·   " + t("strict"))
        self.pipeline.setItemText(1, t("flex"))
        self.device.setItemText(0, "DirectML  ·  " + t("auto"))
        self.size.setItemText(0, t("same"))
        self.chip.setAlignment(
            Qt.AlignVCenter | (Qt.AlignRight if self.isRightToLeft() else Qt.AlignLeft)
        )
        self.chip.setText(self.adaps[0]["name"] if self.adaps else "CPU")
        self.chip.setToolTip(
            "\n".join(f"#{a['id']}   {a['name']}  {a['gb']} GB" for a in self.adaps)
            or "CPU"
        )
        self.scope.update()
        self.note(t("ready"))
        self.relabeling = True
        self.mode_changed()
        self.relabeling = False
        self.refresh()
        if self.current() in self.meta:
            if self.scope.after is None:
                self.result.setText(t("hint"))
            else:
                self.result.setText(t("done"))
        if not self.current():
            self.file.setText(t("screen"))
            self.info.setText(t("goto"))
        for k, labs in self.rowLabels.items():
            if k in self.outs:
                labs[1].setText(t("saved"))
        self.resizeEvent(None)

    def resizeEvent(self, e):
        if hasattr(self, "locLbl"):
            width = self.width()
            self.left.setFixedWidth(max(178, min(272, int(width * 0.18))))
            self.right.setFixedWidth(max(282, min(380, int(width * 0.243))))
            self.advanced.setText(self.t("pro") if width >= 1300 else "")
            self.helpBtn.setText(self.t("guide") if width >= 1180 else "")
            self.logBtn.setText(self.t("log") if width >= 1250 else "")
            self.chipIcon.setVisible(width >= 1150)
            self.frameNo.setVisible(width >= 1150)
            for w, k, limit in [
                (self.openBtn, "open", self.left.width() - 112),
                (self.tryBtn, "preview", int(width * 0.24)),
                (self.loc, "outdir", int(width * 0.14)),
                (self.helpBtn, "guide", 158),
                (self.advanced, "pro", 192),
                (self.logBtn, "log", 130),
            ]:
                if w.text():
                    w.setText(
                        w.fontMetrics().elidedText(self.t(k), Qt.ElideRight, limit)
                    )
            for i, key in enumerate(("original", "compare", "after")):
                b = self.views.button(i)
                b.setText(
                    b.fontMetrics().elidedText(
                        self.t(key),
                        Qt.ElideRight,
                        max(58, min(130, (width - 840) // 3)),
                    )
                )
            self.library.setText(
                self.library.fontMetrics().elidedText(
                    self.t("media"), Qt.ElideRight, self.left.width() - 115
                )
            )
            self.resizeLabels()
            self.refresh()
        if e:
            super().resizeEvent(e)

    def resizeLabels(self):
        for i, key in enumerate(("natural", "detail", "onnx", "flash")):
            w = self.modes.button(i)
            w.setText(
                w.fontMetrics().elidedText(
                    self.t(key), Qt.ElideRight, self.right.width() // 2 - 66
                )
            )
        for i, k in enumerate(("enhance", "output")):
            w = self.panelTabs.button(i)
            w.setText(
                w.fontMetrics().elidedText(
                    self.t(k), Qt.ElideRight, self.right.width() // 2 - 82
                )
            )
        for w, k in [(self.gpu, "gpu"), (self.audio, "audio")]:
            w.setText(
                w.fontMetrics().elidedText(
                    self.t(k), Qt.ElideRight, self.right.width() - 68
                )
            )

    def note(self, t):
        elide(self.status, t, max(80, self.status.width() - 2))

    def help(self, focus=None):
        t = self.t
        d = QDialog(self)
        d.setWindowTitle(t("guide") + "   /   Moli Studio")
        d.resize(min(640, self.width() - 48), min(710, self.height() - 33))
        layout = QVBoxLayout(d)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)
        layout.addWidget(
            row(
                glyph("help", "#b197ff", 24),
                label(t("guide"), "brand"),
                None,
                label("F1", "chip"),
            )
        )
        search = QLineEdit()
        search.setPlaceholderText(t("helpsearch"))
        search.setClearButtonEnabled(True)
        layout.addWidget(search)
        view = QScrollArea()
        view.setWidgetResizable(True)
        frame, col = box(True, 16, 12, "panel")
        view.setWidget(frame)
        layout.addWidget(view, 1)
        topics = [
            "steps",
            "visual",
            "open",
            "folder",
            "remove",
            "clear",
            "timeline",
            "preview",
            "original",
            "compare",
            "after",
            "fit",
            "play",
            "path",
            "model",
            "flash",
            "onnx",
            "natural",
            "detail",
            "intensity",
            "clarity",
            "choose",
            "device",
            "size",
            "codec",
            "rate",
            "gpu",
            "audio",
            "output",
            "outdir",
            "export",
            "cancel",
            "status",
            "log",
            "reset",
            "language",
            "pro",
        ]
        section = {"steps": "steps", "model": "mode"}
        titles = {
            "play": ["play", "watch"],
            "timeline": ["timeline", "first", "next"],
            "outdir": ["outdir", "restore", "reveal"],
        }
        keys = {
            "steps": "",
            "open": "Ctrl + O",
            "timeline": "←   →",
            "export": "Ctrl + Enter",
            "remove": "Delete",
            "path": "DLSS-NR",
            "device": "DirectML   /   CPU",
            "codec": "H.264    HEVC    ProRes",
        }
        items = []
        for k in topics:
            name = "   /   ".join(t(z) for z in titles.get(k, [section.get(k, k)]))
            detail = t(k + "Info")
            block, bl = box(True, space=7)
            title = label(name, "accent" if k + "Info" == focus else "title")
            title.setWordWrap(True)
            text = label(detail)
            text.setWordWrap(True)
            text.setTextInteractionFlags(Qt.TextSelectableByMouse)
            add(
                bl,
                row((title, 1), label(keys[k], "chip")) if keys.get(k) else title,
                text,
                6,
                line(),
            )
            col.addWidget(block)
            items.append(
                (
                    block,
                    (name + " " + detail + " " + keys.get(k, "")).casefold(),
                    k + "Info",
                )
            )
        empty = self.lab_dialog(t("noresult"))
        add(col, empty, None)

        def find(query):
            matched = 0
            for b, text, k in items:
                ok = query.casefold().strip() in text
                b.setVisible(ok)
                matched += int(ok)
            empty.setVisible(not matched)
            view.verticalScrollBar().setValue(0)

        find("")
        search.textChanged.connect(find)
        layout.addWidget(row(None, button(t("close"), d.accept, "cta")))
        if focus:

            def scroll():
                for b, _, k in items:
                    if k == focus:
                        view.verticalScrollBar().setValue(b.y() - 10)

            QTimer.singleShot(25, scroll)
        d.exec()

    def lab_dialog(self, text):
        return label(text, "muted")

    def pipeline_change(self, *a):
        strict = self.pipeline.currentIndex() == 0
        self.modes.button(3).setEnabled(strict and self.canflash)
        if strict and self.canflash:
            self.modes.button(3).setChecked(True)
        elif self.modes.checkedId() in (-1, 3):
            self.modes.button(2 if self.models.count() else 0).setChecked(True)
        self.mode_changed()

    def mode_changed(self, *a):
        i = self.modes.checkedId()
        if i < 0:
            return
        self.modelbox.setVisible(i == 2)
        self.modes.button(3).setToolTip(
            self.t("flashInfo")
            if self.canflash and self.pipeline.currentIndex() == 0
            else self.t("unavailable") + " · DLSS-NR / CUDA BF16 / 12 GB+"
        )
        self.modes.button(3).setStyleSheet(
            ""
            if self.canflash and self.pipeline.currentIndex() == 0
            else "color:#737283;background:#1c1d25;border:1px solid #282936;"
        )
        self.hint.setText(
            self.t(["naturalInfo", "detailInfo", "onnxInfo", "flashInfo"][i])
        )
        self.pathinfo.setText(
            self.t("locked" if self.pipeline.currentIndex() == 0 else "direct")
        )
        self.changed()

    def reset(self):
        self.pipeline.setCurrentIndex(0 if self.nr else 1)
        self.modes.button(
            3 if self.canflash else 2 if self.models.count() else 0
        ).setChecked(True)
        self.pipeline_change()
        self.clarity.setValue(60)
        self.strength.setValue(75)
        self.device.setCurrentIndex(0)
        self.size.setCurrentIndex(0)
        self.rate.setValue(16)
        self.codec.setCurrentIndex(0)
        self.audio.setChecked(True)
        self.gpu.setChecked(True)
        self.mode_changed()

    def clarity_change(self, *args):
        self.clarityValue.setText(str(self.clarity.value()) + "%")
        if self.basePreview is not None and self.scope.after is not None:
            self.redraw.start(45)

    def sharpenPreview(self):
        if self.basePreview is None or self.scope.after is None:
            return
        self.scope.after = image(video.finish(self.basePreview, self.clarity.value()))
        if self.scope.view == 0:
            self.zoom_pair()
        self.scope.update()

    def magnify(self):
        if self.busy or self.current() not in self.meta:
            return
        if self.scope.after is None:
            self.preview(True)
        else:
            self.zoom_pair()

    def zoom_pair(self):
        self.scope.view = 3
        self.scope.pan = type(self.scope.pan)()
        self.scope.scaleTo(2)
        self.views.setExclusive(False)
        for b in self.views.buttons():
            b.setChecked(False)
        self.views.setExclusive(True)
        self.advanced.setChecked(True)
        self.scope.update()

    def fit_all(self):
        if self.scope.view == 3:
            self.views.button(1).setChecked(True)
            self.set_view(1)
        self.scope.scaleTo(1)

    def add_model(self, p):
        p = p.resolve()
        i = self.models.findData(str(p))
        if i < 0:
            names = {
                "realesrgan-x2plus": "Real-ESRGAN  2×",
                "realesr-general-x4v3-dn50": "Real-ESR  4×  Lite",
            }
            self.models.addItem(names.get(p.stem, p.stem), str(p))
            i = self.models.count() - 1
        self.models.setCurrentIndex(i)
        self.models.setToolTip(self.t("chooseInfo") + "\n" + str(p))

    def choose_model(self):
        f, _ = QFileDialog.getOpenFileName(
            self, self.t("choose"), str(BASE / "models"), "ONNX (*.onnx)"
        )
        if f:
            self.add_model(Path(f))
            self.settings.setValue("model", f)
            self.changed()

    def options(self):
        return dict(
            pipeline=self.pipeline.currentData(),
            clarity=self.clarity.value(),
            backends=hardware.order(self.adaps, self.device.currentData()),
            mode=["natural", "detail", "onnx", "flash"][self.modes.checkedId()],
            strength=self.strength.value(),
            size=self.size.currentData(),
            codec=self.codec.currentData(),
            audio=self.audio.isChecked(),
            gpu=self.gpu.isChecked(),
            bitrate=self.rate.value(),
            path=self.models.currentData(),
            device=self.device.currentData(),
        )

    def specs(self, *a):
        mp4 = self.codec.currentData() != "prores"
        self.rateRow.setVisible(mp4)
        self.gpu.setVisible(mp4)
        info = self.meta.get(self.current())
        if info:
            try:
                w, h = video.output_size(
                    info["width"], info["height"], self.size.currentData()
                )
            except ValueError as ex:
                self.spec.setText(str(ex))
                return
            self.spec.setText(
                f"{self.codec.currentText().split()[0]}   ·   {w} × {h}   ·   {info['fps']:.3f}".rstrip(
                    "0"
                ).rstrip(".")
                + " fps"
            )
        else:
            self.spec.setText(
                self.codec.currentText()
                + "    ·    "
                + self.size.currentText().split("  ")[0]
            )

    def changed(self, *a):
        self.clarityValue.setText(str(self.clarity.value()) + "%")
        self.value.setText(str(self.strength.value()) + "%")
        self.models.setToolTip(
            self.t("chooseInfo") + "\n" + (self.models.currentData() or "")
        )
        if self.sender() == self.models and self.models.currentData():
            self.settings.setValue("model", self.models.currentData())
        self.specs()
        if not getattr(self, "relabeling", False):
            self.schedule(300)

    def current(self):
        it = self.list.currentItem()
        return it.data(Qt.UserRole) if it else None

    def refresh(self):
        n = len(self.items)
        self.count.setText(str(n))
        self.empty.setVisible(not n)
        self.exportBtn.setText(
            self.exportBtn.fontMetrics().elidedText(
                self.t("export"), Qt.ElideRight, 168
            )
            + (f"   {n}" if n else "")
        )
        self.exportBtn.setEnabled(bool(n) and not self.busy and len(self.meta) == n)
        self.removeBtn.setEnabled(n > 0 and not self.busy)
        self.clearBtn.setEnabled(n > 0 and not self.busy)
        self.advanced.setEnabled(self.current() in self.meta and not self.busy)
        self.tryBtn.setEnabled(self.current() in self.meta and not self.busy)
        self.seek.setEnabled(self.current() in self.meta and not self.busy)
        elide(
            self.locLbl,
            self.folder or self.t("near") + "  /  Moli",
            min(290, max(self.width() // 6 - 12, 95)),
        )
        self.viewOutput.setEnabled(self.current() in self.outs)
        self.source.setEnabled(bool(self.current()))
        self.defaultLoc.setVisible(bool(self.folder))
        self.defaultLoc.setEnabled(not self.busy)
        self.dest.setEnabled(bool(self.folder or self.current() or self.last))

    def browse(self):
        if self.busy:
            return
        fs, _ = QFileDialog.getOpenFileNames(
            self, self.t("open"), "", f"Video ({FORMATS})"
        )
        self.include(fs)

    def pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, self.t("folder"))
        if d:
            self.include([d])

    def dragEnterEvent(self, e):
        if not self.busy and e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.include([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])
        e.acceptProposedAction()

    def include(self, files):
        if self.busy:
            return
        start = self.list.count()
        for f in files:
            root = Path(f)
            try:
                paths = sorted(root.iterdir()) if root.is_dir() else [root]
            except OSError as ex:
                self.note(self.t("error"))
                continue
            for p in paths:
                if not p.is_file() or "*" + p.suffix.lower() not in FORMATS.split():
                    continue
                key = str(p.resolve())
                if key in self.items:
                    continue
                it = QListWidgetItem()
                it.setData(Qt.UserRole, key)
                it.setSizeHint(QSize(160, 79))
                it.setToolTip(key)
                self.items[key] = it
                self.list.addItem(it)
                card, cl = box(True, (9, 6, 9, 6), 4)
                name = label()
                elide(name, p.name, self.left.width() - 51)
                thumb = label()
                thumb.setFixedSize(55, 33)
                thumb.setAlignment(Qt.AlignCenter)
                thumb.setStyleSheet("background:#111419;border-radius:3px")
                desc = label(self.t("loading"), "muted")
                desc.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
                add(cl, name, row(thumb, (desc, 1)))
                self.list.setItemWidget(it, card)
                self.rowLabels[key] = (thumb, desc, name)
                self.scan.submit(self.inspect, key)
        self.refresh()
        if self.list.count() > start:
            self.list.setCurrentRow(start)
        elif files:
            self.note(self.t("nomedia"))

    def inspect(self, key):
        try:
            info = video.probe(key)
            if self.closing:
                return
            frame = video.read_frame(key, min(0.5, info["duration"] * 0.2))
            thumb = image(frame).scaled(
                110, 66, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.bus.meta.emit(key, info, thumb)
        except Exception as ex:
            self.bus.meta.emit(key, None, str(ex))

    def loaded(self, key, info, thumb):
        if key not in self.items:
            return
        lab, d, _ = self.rowLabels[key]
        if info:
            self.meta[key] = info
            lab.setPixmap(
                QPixmap.fromImage(thumb).scaled(
                    55, 33, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )
            dur = (
                clock(info["duration"]).split(".")[0]
                if info["duration"] >= 1
                else f"{info['duration']:.2f}s"
            )
            desc = (
                f"{info['width']} × {info['height']}\n{dur}  ·  {info['fps']:.2f}".rstrip(
                    "0"
                ).rstrip(".")
                + " fps"
            )
            d.setText(desc)
            if key == self.current():
                self.select()
        else:
            d.setText(self.t("failed"))
            d.setToolTip(thumb)
            self.note(self.t("error"))
            self.logs.append(Path(key).name + "  " + thumb)
            if key == self.current():
                self.scope.showPair(error=self.t("error"))
        self.refresh()

    def load_strip(self, key, seconds):
        frames = []
        try:
            for n in range(10):
                if self.closing or key != self.strip_key or self.busy:
                    return
                a = image(video.read_frame(key, seconds * (n + 0.5) / 10))
                b = a.scaled(
                    190, 96, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
                )
                frames.append(
                    b.copy((b.width() - 190) // 2, (b.height() - 96) // 2, 190, 96)
                )
            self.bus.strip.emit(key, frames)
        except Exception:
            return

    def receive_strip(self, key, frames):
        if key not in self.items:
            return
        if len(self.thumbs) >= 12:
            self.thumbs.pop(next(iter(self.thumbs)))
        self.thumbs[key] = frames
        if key == self.current():
            self.seek.set_frames(frames)

    def select(self, *a):
        key = self.current()
        self.token += 1
        self.wait.stop()
        self.refresh()
        info = self.meta.get(key)
        self.specs()
        self.advanced.setChecked(False)
        self.basePreview = None
        self.views.button(1).setChecked(True)
        self.scope.view = 1
        self.scope.showPair(error=self.t("loading") if key else "")
        self.scope.scaleTo(1)
        self.strip_key = key
        self.seek.set_frames(self.thumbs.get(key, []))
        if info and key not in self.thumbs and info["duration"] > 1.0:
            self.scan.submit(self.load_strip, key, info["duration"])
        self.seek.blockSignals(True)
        self.seek.setRange(0, max(0, info["frames"] - 1) if info else 0)
        self.seek.setValue(0)
        self.seek.blockSignals(False)
        self.file.setText(self.t("screen"))
        if key:
            elide(self.file, Path(key).name, max(100, self.file.width()))
        self.result.clear()
        self.frameNo.clear()
        self.time.setText("00:00.000   /   00:00.000")
        if not info:
            self.info.setText(self.t("hint"))
            return
        tt = f"{info['width']} × {info['height']}   ·   {info['fps']:g} fps   ·   {info['codec'].upper()}   ·   {info['bitdepth']} bit   ·   {info['audio'] or self.t('silent')}"
        self.info.setText(tt)
        self.info.setToolTip(tt)
        self.seek_changed()

    def remove(self):
        key = self.current()
        if not key or self.busy:
            return
        self.thumbs.pop(key, None)
        self.meta.pop(key, None)
        self.items.pop(key)
        self.rowLabels.pop(key)
        self.outs.pop(key, None)
        self.list.takeItem(self.list.currentRow())
        self.select()

    def clear(self):
        if self.busy:
            return
        self.thumbs.clear()
        self.items.clear()
        self.meta.clear()
        self.rowLabels.clear()
        self.outs.clear()
        self.list.clear()
        self.select()
        self.note(self.t("ready"))
        self.progress.setValue(0)

    def set_view(self, index):
        if self.scope.view == 3:
            self.scope.scaleTo(1)
        self.advanced.setChecked(False)
        if (
            index
            and self.scope.after is None
            and self.current() in self.meta
            and not self.busy
        ):
            self.preview(True)
        self.scope.view = index
        self.scope.update()

    def step(self, i):
        if not self.busy:
            self.seek.setValue(self.seek.value() + i)

    def seek_changed(self, *a):
        info = self.meta.get(self.current())
        if not info:
            return
        self.time.setText(
            clock(self.seek.value() / info["fps"]) + "   /   " + clock(info["duration"])
        )
        self.frameNo.setText(f"{1 + self.seek.value()} / {info['frames']}")
        self.schedule(180)

    def schedule(self, ms=180):
        if self.busy or self.closing or self.current() not in self.meta:
            return
        self.token += 1
        if self.preview_future:
            self.preview_future.cancel()
        if self.scope.view == 3:
            self.advanced.setChecked(False)
            self.views.button(1).setChecked(True)
            self.scope.view = 1
            self.scope.scaleTo(1)
        self.basePreview = None
        self.scope.after = None
        self.scope.update()
        self.result.setText(self.t("loading"))
        self.wait.start(ms)

    def get_model(self, opts):
        if opts["mode"] != "onnx":
            self.cached = None
            return None
        path = opts["path"]
        if not path:
            raise ValueError(self.t("choose"))
        ident = (path, os.stat(path).st_mtime_ns, opts["device"])
        if self.cached is None or self.cached[0] != ident:
            self.cached = None
            self.cached = (ident, LocalModel(path, device=opts["device"], tile=384))
        return self.cached[1]

    def preview(self, full=False):
        key = self.current()
        if self.busy or key not in self.meta or self.closing:
            return
        if full:
            self.advanced.setChecked(False)
            self.wait.stop()
            self.token += 1
        self.result.setText(self.t("wait") if full else self.t("loading"))
        self.preview_future = self.pool.submit(
            self.make_pair,
            self.token,
            key,
            self.seek.value() / self.meta[key]["fps"],
            self.options(),
            full,
        )

    def make_pair(self, token, key, sec, opts, full):
        a = None
        try:
            t = time.monotonic()

            def stop():
                return self.closing or token != self.token

            if stop():
                return
            f = video.read_frame(key, sec)
            a = image(f)
            if stop():
                return
            if not full:
                self.bus.pair.emit(token, a, None, self.t("hint"), "")
                return
            m = self.get_model(opts)
            b = stack.preview(BASE, key, sec, dict(opts, clarity=0), m, stop)
            dev = ("DLSS-NR + " if opts["pipeline"] == "strict" else "") + {
                "flash": "FlashVSR 1.1",
                "onnx": ("DirectML" if m and "Dml" in m.provider else "CPU")
                + " · ONNX",
                "natural": self.t("natural"),
                "detail": self.t("detail"),
            }[opts["mode"]]
            if not stop():
                self.bus.pair.emit(
                    token, a, b, dev + f"   ·   {time.monotonic() - t:.2f} s", ""
                )
        except Exception as ex:
            if token == self.token:
                self.bus.pair.emit(token, a, None, self.t("failed"), str(ex))

    def display(self, token, a, b, desc, error):
        if token != self.token:
            return
        self.basePreview = b if hasattr(b, "shape") else None
        if self.basePreview is not None:
            b = image(video.finish(b, self.clarity.value()))
        self.scope.showPair(a, b, self.t("failed") if error else "")
        if b is not None:
            self.zoom_pair()
        elif error:
            self.advanced.setChecked(False)
        self.result.setText(desc)
        self.result.setToolTip(error or desc)
        if error:
            self.note(self.t("check"))
            self.logs.append(error)
        elif not self.busy:
            self.note(self.t("done") if b is not None else self.t("hint"))

    def default_folder(self):
        self.settings.remove("folder")
        self.folder = ""
        self.last = None
        self.refresh()

    def choose_out(self):
        f = QFileDialog.getExistingDirectory(self, self.t("outdir"), self.folder)
        if f:
            self.folder = f
            self.settings.setValue("folder", f)
            self.last = None
            self.refresh()

    def reveal(self):
        folder = (
            Path(self.folder)
            if self.folder
            else self.last
            or (Path(self.current()).parent / "Moli" if self.current() else None)
        )
        if folder:
            if not folder.is_dir():
                folder = folder.parent
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def play_source(self):
        if self.current():
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.current()))

    def play_out(self):
        if self.current() in self.outs:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.outs[self.current()]))

    def report(self):
        msg = QMessageBox(self)
        msg.setWindowTitle(self.t("log"))
        msg.setTextFormat(Qt.PlainText)
        msg.setText(self.logs[-1][:310] if self.logs else self.t("none"))
        if self.logs:
            msg.setDetailedText("\n\n".join(self.logs))
        msg.exec()

    def lock(self, busy):
        self.busy = busy
        for w in [
            self.openBtn,
            self.openFolder,
            self.advanced,
            self.params,
            self.tryBtn,
            self.loc,
            self.resetBtn,
            self.userLanguage,
            self.seek,
            self.list,
        ]:
            w.setEnabled(not busy)
        self.stopBtn.setVisible(busy)
        self.stopBtn.setEnabled(busy)
        self.exportBtn.setVisible(not busy)
        self.refresh()

    def stop(self):
        self.killed.set()
        self.note(self.t("stop"))
        self.stopBtn.setEnabled(False)

    def start(self):
        if self.busy or not self.items:
            return
        if len(self.items) != len(self.meta):
            self.note(self.t("need"))
            return
        opts = self.options()
        if opts["mode"] == "onnx" and not opts["path"]:
            self.choose_model()
            opts = self.options()
            if not opts["path"]:
                return
        self.wait.stop()
        self.token += 1
        self.killed.clear()
        self.lock(True)
        self.progress.setValue(0)
        self.note(self.t("working"))
        self.outs.clear()
        self.refresh()
        self.pool.submit(self.batch, list(self.items), opts, self.folder)

    def batch(self, keys, opts, folder):
        send = self.bus.event.emit
        n = len(keys)
        good = bad = 0
        try:
            m = self.get_model(opts)
            for i, key in enumerate(keys):
                if self.killed.is_set():
                    break
                src = Path(key)
                d = Path(folder) if folder else src.parent / "Moli"
                ext = ".mov" if opts["codec"] == "prores" else ".mp4"
                dst = d / (src.stem + "_Moli" + ext)
                j = 1
                while dst.exists():
                    j += 1
                    dst = d / (src.stem + f"_Moli_{j}" + ext)

                def feedback(p, text):
                    send(
                        "progress",
                        (
                            (i + p) / n,
                            f"{i + 1}/{n}   ·   {int(p * 100)}%   ·   "
                            + (
                                text
                                if self.lang == "zh"
                                else (
                                    "DLSS-NR"
                                    if "DLSS" in text
                                    else "FlashVSR 1.1"
                                    if "FlashVSR" in text
                                    else self.t("working")
                                )
                            ),
                        ),
                    )

                try:
                    send("begin", (key, self.t("working")))
                    stack.render(BASE, src, dst, opts, feedback, self.killed.is_set, m)
                    good += 1
                    send("saved", (key, str(dst)))
                except InterruptedError:
                    send("begin", (key, self.t("stopped")))
                    break
                except Exception as ex:
                    bad += 1
                    send("error", (key, str(ex)))
        except Exception as ex:
            bad += 1
            send("error", (keys[0], str(ex)))
        finally:
            send("end", (good, bad, self.killed.is_set()))

    def on_event(self, kind, val):
        if kind == "progress":
            self.progress.setValue(round(val[0] * 1000))
            self.note(val[1])
            return
        if kind == "end":
            self.lock(False)
            ok, fail, stopped = val
            if not stopped and not fail:
                self.progress.setValue(1000)
            self.note(
                (self.t("stopped") + "   ·   " if stopped else "")
                + self.t("saved")
                + f" {ok}"
                + (
                    f"   ·   {fail} " + self.t("failed") + "  ·  " + self.t("error")
                    if fail
                    else ""
                )
            )
            if self.close_after:
                QTimer.singleShot(0, self.close)
            return
        key, value = val
        desc = self.rowLabels[key][1]
        if kind == "saved":
            self.outs[key] = value
            self.last = Path(value).parent
            self.logs.append(self.t("saved") + "  " + value)
            desc.setText(self.t("saved"))
            desc.setToolTip(value)
        elif kind == "error":
            self.logs.append(Path(key).name + "  " + value)
            desc.setText(self.t("failed"))
            desc.setToolTip(value)
        else:
            desc.setText(value)
        self.refresh()

    close_after = False

    def closeEvent(self, e):
        if self.busy:
            if (
                QMessageBox.question(
                    self,
                    self.t("working"),
                    self.t("quit"),
                )
                == QMessageBox.Yes
            ):
                self.close_after = True
                self.stop()
            e.ignore()
            return
        self.closing = True
        self.token += 1
        self.wait.stop()
        self.scan.shutdown(wait=False, cancel_futures=True)
        self.pool.shutdown(wait=False, cancel_futures=True)
        e.accept()


def self_test(app):
    """Exercise the packaged UI and actual local inference from a temporary synthetic clip."""
    import tempfile
    import traceback

    with tempfile.TemporaryDirectory(prefix="moli_test_") as folder:
        root = Path(folder)
        w = Studio()
        try:
            w.setAttribute(Qt.WA_DontShowOnScreen)
            w.show()

            def wait_for(done):
                deadline = time.monotonic() + 300
                while not done():
                    app.processEvents()
                    time.sleep(0.02)
                    if time.monotonic() > deadline or w.logs and not w.outs:
                        raise RuntimeError(str(w.logs) or "UI test timed out")

            f = root / "sample.mp4"
            subprocess.run(
                video._ff()
                + [
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=s=640x360:r=25",
                    "-frames:v",
                    "5",
                    "-c:v",
                    "libx264",
                    str(f),
                ],
                check=True,
                timeout=20,
                creationflags=video._FLAGS,
            )
            w.folder = str(root)
            w.include([str(f)])
            wait_for(lambda: w.scope.before is not None)
            if "--compat-test" in sys.argv or "--direct-test" in sys.argv:
                w.pipeline.setCurrentIndex(1)
                w.modes.button(2).click()
                w.device.setCurrentIndex(
                    1 if "--direct-test" in sys.argv else w.device.count() - 1
                )
                w.gpu.setChecked(False)
            elif w.canflash:
                assert w.options()["mode"] == "flash"
            w.tryBtn.click()
            wait_for(lambda: w.scope.after is not None)
            assert w.scope.view == 3
            previous = w.scope.after
            w.clarity.setValue(0)
            wait_for(lambda: w.scope.after is not previous)
            assert previous != w.scope.after
            w.clarity.setValue(60)
            w.exportBtn.click()
            wait_for(lambda: not w.busy)
            assert w.outs and video.probe(next(iter(w.outs.values())))["frames"] == 5
            return 0
        except Exception:
            if os.getenv("MOLI_TEST_LOG"):
                Path(os.environ["MOLI_TEST_LOG"]).write_text(
                    traceback.format_exc() + str(w.logs), encoding="utf8"
                )
            if sys.stderr:
                traceback.print_exc()
            return 1
        finally:
            w.killed.set()
            w.busy = False
            w.close()
            w.pool.shutdown(wait=True)
            w.scan.shutdown(wait=True)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLES)
    if sys.argv[1:] in (["--self-test"], ["--compat-test"], ["--direct-test"]):
        return self_test(app)
    window = Studio()
    window.show()
    if sys.platform == "win32":
        import ctypes

        dark = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(int(window.winId())), 20, ctypes.byref(dark), 4
        )
    window.include([f for f in sys.argv[1:] if Path(f).exists()])
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
