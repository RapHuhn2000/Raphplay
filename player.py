"""Raphplay - media player.

Copyright (c) 2026 RapHuhn2000. All rights reserved.
"""
import i18n, cast
import time
import sys, os, bisect, random, re, json, subprocess, tempfile, threading, urllib.parse, urllib.request
from PySide6.QtCore import Qt, QTimer, QSettings, QEvent, QUrl, QObject, Signal, QByteArray, QPoint, QSize, QLocale, QVariantAnimation, QEasingCurve, QPropertyAnimation, QAbstractNativeEventFilter
from PySide6.QtGui import QCursor, QAction, QActionGroup, QKeySequence, QIcon, QPixmap, QPainter, QImage, QRadialGradient, QColor, QBrush, QPainterPath
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput, QVideoSink, QMediaMetaData
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtCore import QStandardPaths
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QSlider, QLabel, QFileDialog, QStyle, QDockWidget, QListWidget, QInputDialog, QMenu, QMessageBox, QLineEdit, QDialog, QCheckBox, QComboBox, QFormLayout, QDialogButtonBox, QMenuBar, QSizePolicy, QStackedLayout, QGraphicsOpacityEffect, QAbstractItemView, QListWidgetItem)

QSS = """
QMainWindow,QWidget{background:#24242c;color:#e8e8ee;font-family:'Segoe UI';font-size:13px;}
QMenuBar{background:#101014;} QMenuBar::item{padding:6px 10px;border-radius:8px} QMenuBar::item:selected{background:#33333d}
QMenu{background:#1b1b22;border:1px solid #3a3a46;padding:4px;border-radius:8px} QMenu::item{padding:6px 24px;border-radius:6px}
QMenu::item:selected{background:#33333d} QMenu::separator{height:1px;background:#3a3a46;margin:4px 8px}
QPushButton{background:transparent;border:none;min-width:36px;max-width:36px;min-height:36px;max-height:36px;padding:0;border-radius:18px}
QPushButton:hover{background:#33333d} QPushButton:pressed{background:#3f3f4b} QPushButton:checked{background:#4d7c5cff}
QPushButton[pill="true"]{min-width:0px;max-width:400px;min-height:30px;max-height:30px;padding:0 14px;border-radius:15px;background:#2c2c36;font-weight:600}
QPushButton[pill="true"][big="true"]{min-height:44px;max-height:44px;border-radius:22px;padding:0 22px;background:rgba(255,255,255,0.09);border:1px solid rgba(255,255,255,0.14);font-size:14px}
QPushButton[pill="true"][big="true"]:hover{background:rgba(255,255,255,0.18)}
QPushButton[pill="true"]:hover{background:#3a3a46} QPushButton[pill="true"]:checked{background:#7c5cff;color:#fff}
QPushButton#playBtn{min-width:54px;max-width:54px;min-height:54px;max-height:54px;border-radius:27px;background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #7c5cff,stop:1 #c084fc)}
QPushButton#playBtn:hover{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #9378ff,stop:1 #d6a3ff)}
QPushButton#playBtn:pressed{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #6747e6,stop:1 #a96ce6)}
#ctl QSlider::groove:horizontal,#ctl #seek::groove:horizontal{background:#3b3b48}
#ctl QLabel,#ctl QSlider{background:transparent;color:#e9e9ef} QLabel{background:transparent}
#title{background:#101014} #title QMenuBar{background:transparent} #title QPushButton{min-width:46px;max-width:46px;min-height:40px;max-height:40px;border-radius:0}
#title QPushButton#closeBtn:hover{background:#e5484d} #wtitle{color:#8c88a8;font-size:12px}
#seek::groove:horizontal{height:6px;border-radius:3px;background:#3a3a46} #seek::sub-page:horizontal{height:6px;border-radius:3px;background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #7c5cff,stop:1 #c084fc)}
#seek::handle:horizontal{background:#fff;width:14px;margin:-4px 0;border-radius:7px} #seek::handle:horizontal:hover{background:#c084fc}
QSlider::groove:horizontal{height:4px;background:#3a3a46;border-radius:2px}
QSlider::sub-page:horizontal{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #7c5cff,stop:1 #c084fc);border-radius:2px}
QSlider::handle:horizontal{background:#fff;width:12px;margin:-5px 0;border-radius:6px}
QSlider::handle:horizontal:hover{background:#7c5cff}
QDockWidget::title{background:#101014;padding:6px}
QListWidget{background:#15151a;border:none} QListWidget::item{padding:6px;border-radius:6px}
QListWidget::item:selected{background:#7c5cff;color:#fff}
QToolTip{background:#1b1b22;color:#e8e8ee;border:1px solid #3a3a46}
#ctl{background:rgba(18,18,26,218);border:1px solid rgba(255,255,255,0.10);border-radius:22px}
#ctl QPushButton[pill="true"]{background:rgba(255,255,255,0.12);color:#e9e9ef} #ctl QPushButton[pill="true"]:hover{background:rgba(255,255,255,0.22)}
#ctl QPushButton[pill="true"]:checked{background:#7c5cff;color:#fff} #ctl QPushButton:hover{background:rgba(255,255,255,0.14)} #ctl QPushButton:checked{background:#4d7c5cff}
#ctl QPushButton#playBtn:hover{background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #9378ff,stop:1 #d6a3ff)}
"""
VERSION = "0"  # set to the build number by the release workflow
REPO = "RapHuhn2000/Raphplay"

class Updater(QObject):
    found = Signal(int, str, str)   # build, name, download url
    none = Signal(str)
    done = Signal(str)              # path of downloaded exe
    failed = Signal(str)

    def check(self):
        threading.Thread(target=self._check, daemon=True).start()
    def _check(self):
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/tags/latest", headers={"User-Agent": "Raphplay"})
            d = json.load(urllib.request.urlopen(req, timeout=10))
            build = int(re.search(r"(\d+)\s*$", d.get("name", "")).group(1))
            want = "raphplay-setup.exe" if is_installed() else "raphplay-portable.exe"
            asset = next(a for a in d["assets"] if a["name"].lower() == want)
            if build > int(VERSION): self.found.emit(build, d["name"], asset["browser_download_url"])
            else: self.none.emit("Raphplay is up to date.")
        except Exception as e:
            self.failed.emit(f"Update check failed: {e}")
    def download(self, url):
        threading.Thread(target=self._download, args=(url,), daemon=True).start()
    def _download(self, url):
        try:
            dst = os.path.join(tempfile.gettempdir(), "Raphplay_Setup_update.exe" if is_installed() else "Raphplay_update.exe")
            req = urllib.request.Request(url, headers={"User-Agent": "Raphplay"})
            with urllib.request.urlopen(req, timeout=30) as r, open(dst, "wb") as f:
                while True:
                    chunk = r.read(256 * 1024)
                    if not chunk: break
                    f.write(chunk)
            if os.path.getsize(dst) < 1_000_000: raise IOError("download incomplete")
            self.done.emit(dst)
        except Exception as e:
            self.failed.emit(f"Download failed: {e}")

def is_installed():
    """True when running from the installer (an uninstaller sits next to the exe)."""
    return getattr(sys, "frozen", False) and os.path.exists(os.path.join(os.path.dirname(sys.executable), "unins000.exe"))

def apply_update(new_exe):
    if is_installed():   # run the new installer silently; it closes and restarts Raphplay
        subprocess.Popen([new_exe, "/SILENT", "/SUPPRESSMSGBOXES", "/CLOSEAPPLICATIONS", "/NOCANCEL"], close_fds=True); return
    """Replace the running exe after it exits, then restart it."""
    cur = sys.executable
    bat = os.path.join(tempfile.gettempdir(), "raphplay_update.bat")
    with open(bat, "w") as f:
        f.write(f'@echo off\r\nping 127.0.0.1 -n 3 >nul\r\n:retry\r\nmove /y "{new_exe}" "{cur}" >nul 2>&1\r\nif errorlevel 1 (ping 127.0.0.1 -n 2 >nul & goto retry)\r\nstart "" "{cur}"\r\ndel "%~f0"\r\n')
    subprocess.Popen(["cmd", "/c", bat], creationflags=0x08000000, close_fds=True)

LANG = "en"
def tr(t): return i18n.TR.get(LANG, {}).get(t, t)

ICONS = {
    "min": "M5 11h14v2H5z", "max": "M5 5h14v14H5zM7 7v10h10V7z", "restore": "M8 4h12v12h-2V6H8zM4 8h12v12H4zM6 10v8h8v-8z",
    "close": "M6.4 5L12 10.6 17.6 5 19 6.4 13.4 12 19 17.6 17.6 19 12 13.4 6.4 19 5 17.6 10.6 12 5 6.4z",
    "repeat": "M7 7h10v3l4-4-4-4v3H5v6h2zM17 17H7v-3l-4 4 4 4v-3h12v-6h-2z",
    "vol": "M3 9v6h4l5 5V4L7 9zM16.5 12A4.5 4.5 0 0 0 14 8v8a4.5 4.5 0 0 0 2.5-4zM14 3.2v2.1a7 7 0 0 1 0 13.4v2.1a9 9 0 0 0 0-17.6z",
    "mute": "M3 9v6h4l5 5V4L7 9zM16 9.4l1.4-1.4 2.1 2.1L21.6 8 23 9.4l-2.1 2.1L23 13.6 21.6 15l-2.1-2.1L17.4 15 16 13.6l2.1-2.1z",
    "play": "M8 5v14l11-7z", "pause": "M6 5h4v14H6zM14 5h4v14h-4z", "stop": "M6 6h12v12H6z",
    "prev": "M6 6h2v12H6zM9.5 12l8.5 6V6z", "next": "M16 6h2v12h-2zM6 18l8.5-6L6 6z",
    "full": "M5 5h5v2H7v3H5zM14 5h5v5h-2V7h-3zM5 14h2v3h3v2H5zM17 14h2v5h-5v-2h3z",
    "live": "M12 10a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM7.8 7.8a6 6 0 0 0 0 8.4l1.4-1.4a4 4 0 0 1 0-5.6zM16.2 7.8l-1.4 1.4a4 4 0 0 1 0 5.6l1.4 1.4a6 6 0 0 0 0-8.4z", "net": "M4 5h16v10H4zM6 7v6h12V7zM9 17h6v2H9z",
    "mini": "M4 6h16v12H4zM6 8v8h12V8z M12 11h6v5h-6z", "list": "M4 6h16v2H4zM4 11h16v2H4zM4 16h16v2H4z",
    "shuffle": "M16 4h5v5l-2-2-4 4-1.5-1.5 4-4zM3 6h4l9 12h3l-2 2 1.4 1.4L21 18l-3.6-3.4L16 16l-2-2.7L7 6H3zM3 17h4l2-2.7 1.4 1.8L8 19H3z",
}
def icon(name, color="#e8e8ee"):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="{color}" fill-rule="evenodd" d="{ICONS[name]}"/></svg>'
    pm = QPixmap(48, 48); pm.fill(Qt.transparent); pt = QPainter(pm); QSvgRenderer(QByteArray(svg.encode())).render(pt); pt.end()
    return QIcon(pm)
def res(name): return os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), name)

THEMES = {"Violet": ("#7c5cff", "#c084fc"), "Orange": ("#ff7a00", "#ffb454"), "Teal": ("#14b8a6", "#5eead4"), "Rose": ("#ec4899", "#f9a8d4")}
MODES = {
    "AMOLED black": {"#24242c": "#000000", "#101014": "#000000", "#1b1b22": "#0a0a0c", "#15151a": "#050507", "#33333d": "#1a1a20", "#3a3a46": "#26262e", "#2c2c36": "#16161b", "#3f3f4b": "#202028"},
    "Light": {"#24242c": "#f3f3f8", "#101014": "#e3e3ec", "#1b1b22": "#ffffff", "#15151a": "#ffffff", "#33333d": "#dcdce8", "#3a3a46": "#c9c9d8", "#e8e8ee": "#1c1c26", "#2c2c36": "#e7e7f0", "#3f3f4b": "#d2d2e0", "#8c88a8": "#6a6788"},
}
MODE_ICON = {"Dark": "#e8e8ee", "AMOLED black": "#e8e8ee", "Light": "#1c1c26"}
BASE_ACCENT, BASE_ACCENT2 = "#7c5cff", "#c084fc"
SUBS = (".srt", ".vtt")

def read_text(f):
    raw = open(f, "rb").read()
    for enc in ("utf-8-sig", "cp1252"):
        try: return raw.decode(enc)
        except UnicodeDecodeError: pass
    return raw.decode("latin-1")
def parse_subs(f):
    """SRT/VTT -> sorted list of (start_ms, end_ms, text)."""
    def ms(t):
        t = t.strip().replace(",", ".").split(".")
        parts = [int(x) for x in t[0].split(":")]
        while len(parts) < 3: parts.insert(0, 0)
        return ((parts[0]*60 + parts[1])*60 + parts[2])*1000 + int((t[1] + "000")[:3] if len(t) > 1 else 0)
    out = []
    for block in re.split(r"\r?\n\r?\n+", read_text(f).strip()):
        lines = block.splitlines()
        for i, ln in enumerate(lines):
            if "-->" in ln:
                try:
                    a, b = ln.split("-->"); text = re.sub(r"<[^>]+>|\{[^}]*\}", "", "\n".join(lines[i+1:])).strip()
                    if text: out.append((ms(a), ms(b.split()[0]), text))
                except (ValueError, IndexError): pass
                break
    out.sort(); return out

class SeekSlider(QSlider):
    hovered = Signal(float, QPoint)
    left = Signal()
    def __init__(self):
        super().__init__(Qt.Horizontal); self.setMouseTracking(True)
    def mouseMoveEvent(self, e):
        w = max(1, self.width()); self.hovered.emit(min(1, max(0, e.position().x()/w)), e.globalPosition().toPoint()); super().mouseMoveEvent(e)
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:   # click jumps straight to that spot
            self.setValue(self.minimum() + round((self.maximum()-self.minimum()) * e.position().x()/max(1, self.width())))
        super().mousePressEvent(e)
    def leaveEvent(self, e): self.left.emit(); super().leaveEvent(e)

class FxButton(QPushButton):
    """Icon button that grows a little on hover and squeezes on press."""
    def __init__(self, base=20):
        super().__init__(); self.base = base; self.setIconSize(QSize(base, base)); self.setCursor(Qt.PointingHandCursor)
        self.anim = QVariantAnimation(self); self.anim.setDuration(140); self.anim.setEasingCurve(QEasingCurve.OutBack)
        self.anim.valueChanged.connect(lambda v: self.setIconSize(QSize(int(v), int(v))))
    def go(self, size):
        self.anim.stop(); self.anim.setStartValue(float(self.iconSize().width())); self.anim.setEndValue(float(size)); self.anim.start()
    def enterEvent(self, e): self.go(self.base + 3); super().enterEvent(e)
    def leaveEvent(self, e): self.go(self.base); super().leaveEvent(e)
    def mousePressEvent(self, e): self.go(self.base - 3); super().mousePressEvent(e)
    def mouseReleaseEvent(self, e): self.go(self.base + 3); super().mouseReleaseEvent(e)

class TitleBar(QWidget):
    def __init__(self, win):
        super().__init__(); self.win = win; self.setObjectName("title"); self.setFixedHeight(40)
        lay = QHBoxLayout(self); lay.setContentsMargins(12, 0, 0, 0); lay.setSpacing(6)
        self.logo = QLabel(); self.logo.setPixmap(QPixmap(res("icon.png")).scaled(24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation)); lay.addWidget(self.logo)
        self.mbar = QMenuBar(); self.mbar.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred); lay.addWidget(self.mbar)
        lay.addStretch(); self.title = QLabel("Raphplay"); self.title.setObjectName("wtitle"); lay.addWidget(self.title); lay.addStretch()
        self.col = "#e8e8ee"; self.wbs = []
        def wb(name, tip, fn):
            b = QPushButton(); b.setIcon(icon(name)); b.setIconSize(QSize(14, 14)); b.clicked.connect(fn); win.tips.append((b, tip)); lay.addWidget(b); self.wbs.append((b, name)); return b
        self.bMin = wb("min", "Minimize", win.showMinimized); self.bMax = wb("max", "Maximize", win.toggle_max)
        self.bClose = wb("close", "Close", win.close); self.bClose.setObjectName("closeBtn")
    def refresh(self, mode):
        self.col = MODE_ICON.get(mode, "#e8e8ee")
        for b, n in self.wbs:
            if b is not self.bMax: b.setIcon(icon(n, self.col))
        self.sync()
    def sync(self):
        m = self.win.isMaximized(); self.bMax.setIcon(icon("restore" if m else "max", self.col))
        self.win.tips[:] = [(w, k) for w, k in self.win.tips if w is not self.bMax] + [(self.bMax, "Restore" if m else "Maximize")]; self.bMax.setToolTip(tr("Restore" if m else "Maximize"))
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.win.windowHandle(): self.win.windowHandle().startSystemMove()
    def mouseDoubleClickEvent(self, e): self.win.toggle_max()

class Welcome(QWidget):
    """Start screen: slowly moving aurora, logo and quick actions. Also shown for audio-only playback."""
    def __init__(self, win):
        super().__init__(); self.win = win; self.t = 0.0; self.cols = [QColor("#7c5cff"), QColor("#c084fc"), QColor("#ec4899")]; self.tgt = [QColor(c) for c in self.cols]
        self.timer = QTimer(self, interval=40); self.timer.timeout.connect(self.step)
        lay = QVBoxLayout(self); lay.setAlignment(Qt.AlignCenter); lay.setSpacing(10); lay.addStretch(3)
        self.logo = QLabel(); self.logo.setPixmap(QPixmap(res("icon.png")).scaled(132, 132, Qt.KeepAspectRatio, Qt.SmoothTransformation)); self.logo.setAlignment(Qt.AlignCenter); lay.addWidget(self.logo)
        self.title = QLabel("Raphplay"); self.title.setAlignment(Qt.AlignCenter); self.title.setStyleSheet("font-size:38px;font-weight:700;color:#fff;letter-spacing:1px"); lay.addWidget(self.title)
        self.sub = QLabel(); self.sub.setAlignment(Qt.AlignCenter); self.sub.setWordWrap(True); self.sub.setStyleSheet("font-size:14px;color:#b9b3d6"); lay.addWidget(self.sub)
        row = QHBoxLayout(); row.setAlignment(Qt.AlignCenter); row.setSpacing(10); self.row = QWidget(); self.row.setStyleSheet("background:transparent"); self.row.setLayout(row)
        self.btns = []
        for ic, key, fn in (("play", "Open File", win.open_files), ("list", "Open Folder", win.open_folder), ("live", "Stream / URL", win.open_url), ("net", "Network share", win.open_share)):
            b = FxButton(18); b.setIcon(icon(ic)); b.setProperty("pill", True); b.setProperty("big", True); b.setCursor(Qt.PointingHandCursor); b.clicked.connect(fn)
            b.setIconSize(QSize(18, 18)); self.btns.append((b, key)); row.addWidget(b)
        lay.addWidget(self.row); lay.addStretch(4); self.set_playing(None); self.retranslate()
    def retranslate(self):
        for b, k in self.btns: b.setText("  " + tr(k))
        if not self.row.isHidden(): self.sub.setText(tr("Drop a file here, or start with:"))
    def theme_colors(self):
        a, b = THEMES.get(self.win.cfg.value("theme", "Violet"), THEMES["Violet"]); return [QColor(a), QColor(b), QColor("#ec4899")]
    def theme_changed(self): self.tgt = self.theme_colors()
    def set_cover(self, pix):
        if pix is None or pix.isNull():
            self.logo.setPixmap(QPixmap(res("icon.png")).scaled(132, 132, Qt.KeepAspectRatio, Qt.SmoothTransformation)); self.tgt = self.theme_colors(); return
        sq = pix.scaled(230, 230, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation); out = QPixmap(230, 230); out.fill(Qt.transparent)
        pt = QPainter(out); pt.setRenderHint(QPainter.Antialiasing); path = QPainterPath(); path.addRoundedRect(0, 0, 230, 230, 22, 22); pt.setClipPath(path)
        pt.drawPixmap((230 - sq.width()) // 2, (230 - sq.height()) // 2, sq); pt.end(); self.logo.setPixmap(out)
        img = pix.toImage().scaled(24, 24, Qt.IgnoreAspectRatio, Qt.SmoothTransformation); r = g = bl = wsum = 0.0
        for y in range(24):
            for x in range(24):
                c = img.pixelColor(x, y); wgt = 0.05 + c.hsvSaturationF() * c.valueF(); r += c.red()*wgt; g += c.green()*wgt; bl += c.blue()*wgt; wsum += wgt
        base = QColor(int(r/wsum), int(g/wsum), int(bl/wsum)); h, sat, v, _ = base.getHsv(); sat = max(sat, 120); v = max(v, 170)
        self.tgt = [QColor.fromHsv(h % 360, sat, v), QColor.fromHsv((h + 28) % 360, sat, min(255, v + 30)), QColor.fromHsv((h - 40) % 360, sat, v)]
    def set_playing(self, name, cover=None):
        self.set_cover(cover if name is not None else None)
        self.row.setVisible(name is None); self.logo.setVisible(True)
        self.title.setText("Raphplay" if name is None else name); self.title.setStyleSheet("font-size:%dpx;font-weight:700;color:#fff;letter-spacing:1px" % (38 if name is None else 26))
        self.sub.setText(tr("Drop a file here, or start with:") if name is None else "")
    def showEvent(self, e):
        self.timer.start(); fx = QGraphicsOpacityEffect(self); self.setGraphicsEffect(fx)
        an = QPropertyAnimation(fx, b"opacity", self); an.setDuration(450); an.setStartValue(0.0); an.setEndValue(1.0)
        an.finished.connect(lambda: self.setGraphicsEffect(None)); an.start(); self._an = an; super().showEvent(e)
    def hideEvent(self, e): self.timer.stop(); super().hideEvent(e)
    def step(self):
        self.t += 0.04
        for c, t in zip(self.cols, self.tgt): c.setRgb(int(c.red() + (t.red()-c.red())*0.06), int(c.green() + (t.green()-c.green())*0.06), int(c.blue() + (t.blue()-c.blue())*0.06))
        self.update()
    def paintEvent(self, e):
        import math
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); w, h = self.width(), self.height(); p.fillRect(self.rect(), QColor("#0d0c14"))
        for k, c in enumerate(self.cols):
            x = w*(0.5 + 0.38*math.sin(self.t*0.55 + k*2.1)); y = h*(0.5 + 0.30*math.cos(self.t*0.45 + k*1.7)); r = max(w, h)*0.55
            g = QRadialGradient(x, y, r); c1 = QColor(c); c1.setAlpha(110); c2 = QColor(c); c2.setAlpha(0); g.setColorAt(0, c1); g.setColorAt(1, c2)
            p.fillRect(self.rect(), QBrush(g))
        p.end()

class MediaKeys(QAbstractNativeEventFilter):
    """System-wide media keys (play/pause, next, previous, stop) on Windows."""
    VK = {1: 0xB3, 2: 0xB0, 3: 0xB1, 4: 0xB2}
    def __init__(self, win):
        super().__init__(); self.win = win; self.done = False
    def register(self):
        try:
            import ctypes; hwnd = int(self.win.winId())
            for i, vk in self.VK.items(): ctypes.windll.user32.RegisterHotKey(hwnd, 0xA000 + i, 0x4000, vk)
            self.done = True
        except Exception: pass
    def unregister(self):
        if not self.done: return
        import ctypes; hwnd = int(self.win.winId())
        for i in self.VK: ctypes.windll.user32.UnregisterHotKey(hwnd, 0xA000 + i)
        self.done = False
    def nativeEventFilter(self, etype, message):
        try:
            if bytes(etype).decode() == "windows_generic_MSG":
                import ctypes.wintypes as wt
                m = wt.MSG.from_address(int(message))
                if m.message == 0x0312 and 0xA001 <= m.wParam <= 0xA004:
                    w = self.win; {0xA001: w.toggle, 0xA002: w.next, 0xA003: lambda: w.play_idx(w.idx-1), 0xA004: w.stop}[m.wParam](); return True, 0
        except Exception: pass
        return False, 0

class Scanner(QObject):
    done = Signal(list)
    def scan(self, folders):
        threading.Thread(target=self._scan, args=(folders,), daemon=True).start()
    def _scan(self, folders):
        out = []
        for d in folders:
            for root, _, files in os.walk(d):
                out += [os.path.join(root, f) for f in files if f.lower().endswith(EXTS)]
        self.done.emit(sorted(out, key=lambda x: os.path.basename(x).lower()))

def register_defaults():
    """Register Raphplay for common media types (current user) and open the Windows default-apps page."""
    import winreg
    exe = f'"{sys.executable}"' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{os.path.abspath(__file__)}"'
    def setv(path, name, val):
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as k: winreg.SetValueEx(k, name, 0, winreg.REG_SZ, val)
    setv(r"Software\Classes\Raphplay.Media", "", "Raphplay media file")
    setv(r"Software\Classes\Raphplay.Media\shell\open\command", "", exe + ' "%1"')
    setv(r"Software\Raphplay\Capabilities", "ApplicationName", "Raphplay")
    setv(r"Software\Raphplay\Capabilities", "ApplicationDescription", "Raphplay media player")
    for e in EXTS + PLS:
        setv(r"Software\Raphplay\Capabilities\FileAssociations", e, "Raphplay.Media")
        setv(r"Software\Classes\\" + e + r"\OpenWithProgids", "Raphplay.Media", "")
    setv(r"Software\RegisteredApplications", "Raphplay", r"Software\Raphplay\Capabilities")
    os.startfile("ms-settings:defaultapps?registeredAppUser=Raphplay")

PLS = (".m3u", ".m3u8", ".pls")
STREAMS = ("http://", "https://", "rtsp://", "rtmp://", "rtp://", "udp://", "mms://", "srt://", "ftp://")
EXTS = (".mp4",".mkv",".avi",".mov",".webm",".wmv",".flv",".m4v",".ts",".mts",".m2ts",".mpg",".mpeg",".3gp",".ogv",".vob",".divx",".asf",".rm",".rmvb",".mp3",".flac",".wav",".ogg",".oga",".m4a",".aac",".opus",".wma",".aiff",".aif",".ape",".mka",".amr",".mid",".midi")

def is_url(p): return p.lower().startswith(STREAMS)
def norm(p):
    p = p.strip().strip('"')
    if p.startswith("file:///"): p = urllib.parse.unquote(p[8:])
    return p
def title_of(p): return p if is_url(p) else (os.path.basename(p.rstrip("/\\")) or p)
def read_playlist(f):
    """-> list of (path_or_url, title). Understands M3U/M3U8 (#EXTINF, group-title) and PLS."""
    out = []; base = os.path.dirname(f); title = ""; group = ""
    for line in open(f, encoding="utf-8", errors="ignore"):
        line = line.strip()
        if line.startswith("#EXTINF"):
            title = line.split(",", 1)[-1].strip(); g = re.search(r'group-title="([^"]*)"', line); group = g.group(1) if g else ""
            continue
        if f.lower().endswith(".pls"):
            m = re.match(r"File\d+=(.+)", line, re.I)
            if not m: continue
            line = m.group(1)
        elif not line or line.startswith("#"): continue
        out.append((line if is_url(line) or os.path.isabs(line) else os.path.join(base, line), (f"{title}" + (f"  ·  {group}" if group else "")) if title else "")); title = group = ""
    return out
def fmt(ms):
    s = max(ms, 0)//1000; h, r = divmod(s, 3600); m, s = divmod(r, 60)
    return f"{h}:{m:02}:{s:02}" if h else f"{m:02}:{s:02}"

class Player(QMainWindow):
    devicesFound = Signal(list)
    castDone = Signal(str)
    def __init__(self):
        super().__init__()
        global LANG
        self.cfg = QSettings("Raphplay", "Raphplay"); self.tips = []
        code = self.cfg.value("lang") or QLocale.system().name()[:2]; LANG = code if code in dict(i18n.LANGS) else "en"
        self.setWindowFlag(Qt.FramelessWindowHint, True); self.tbar = TitleBar(self); self.mbar = self.tbar.mbar; self.setMenuWidget(self.tbar)
        self.windowTitleChanged.connect(self.tbar.title.setText)
        self.setWindowTitle("Raphplay"); self.resize(1100, 680); self.setAcceptDrops(True)
        self.mp = QMediaPlayer(self); self.ao = QAudioOutput(self); self.mp.setAudioOutput(self.ao)
        self.playlist = []; self.idx = -1; self.seeking = False; self.ab = [None, None]
        self.repeat = 0; self.shuffle = False; self.idle = 0; self.pending_seek = None
        self.video = QVideoWidget(); self.video.setStyleSheet("background:#000"); self.mp.setVideoOutput(self.video)
        self.video.setMouseTracking(True)
        def btn(ic, tip, fn, checkable=False, base=20, color="#e8e8ee"):
            b = FxButton(base); b.setIcon(icon(ic, color)); b.setCheckable(checkable); b.clicked.connect(fn); b.setToolTip(tr(tip)); self.tips.append((b, tip)); return b
        def pill(text, tip, fn, checkable=False):
            b = QPushButton(text); b.setProperty("pill", True); b.setCheckable(checkable); b.setCursor(Qt.PointingHandCursor); b.clicked.connect(fn); b.setToolTip(tr(tip)); self.tips.append((b, tip)); return b
        self.icPlay, self.icPause = icon("play", "#ffffff"), icon("pause", "#ffffff")
        self.bPlay = btn("play", "Play/Pause (Space)", self.toggle, False, 26, "#ffffff"); self.bPlay.setObjectName("playBtn"); self.bPlay.setIcon(self.icPlay)
        bStop = btn("stop", "Stop (S)", self.stop)
        bPrev = btn("prev", "Previous (P)", lambda: self.play_idx(self.idx-1), False, 22)
        bNext = btn("next", "Next (N)", self.next, False, 22)
        bFs = btn("full", "Fullscreen (F)", self.fullscreen); bMini = btn("mini", "Mini player (Ctrl+M)", self.mini)
        self.bShuf = btn("shuffle", "Shuffle", self.set_shuffle, True)
        self.bRep = btn("repeat", "Repeat (R)", self.cycle_repeat, True)
        self.bAB = pill("A-B", "Loop A-B (L)", self.loop_ab, True)
        self.bSpd = pill("1x", "Speed", self.rate_menu)
        self.bVol = btn("vol", "Mute", self.mute)
        self.pos = SeekSlider(); self.pos.setObjectName("seek"); self.pos.setRange(0, 1000)
        self.pos.sliderPressed.connect(lambda: setattr(self, "seeking", True)); self.pos.sliderReleased.connect(self.seek)
        self.tl = QLabel("00:00"); self.tr = QLabel("00:00")
        self.live = QLabel("● LIVE"); self.live.setStyleSheet("color:#ff4d5e;font-weight:600"); self.live.hide()
        self.buf = QLabel(""); self.buf.setStyleSheet("color:#8c88a8")
        self.vol = QSlider(Qt.Horizontal); self.vol.setRange(0, 100); self.vol.setFixedWidth(110)
        self.volL = QLabel("100%"); self.volL.setFixedWidth(40)
        self.vol.valueChanged.connect(lambda v: (self.ao.setVolume(v/100), self.volL.setText(f"{v}%"), self.cfg.setValue("vol", v)))
        sr = QHBoxLayout(); [sr.addWidget(w) for w in (self.tl, self.pos, self.tr, self.live)]
        self.ctl = QWidget(); self.ctl.setObjectName("ctl"); cl = QVBoxLayout(self.ctl); cl.setContentsMargins(14, 8, 14, 10); cl.addLayout(sr)
        row = QHBoxLayout(); row.setSpacing(4); [row.addWidget(w) for w in (self.bShuf, self.bRep, self.bAB)]
        row.addStretch(); [row.addWidget(w) for w in (bStop, bPrev, self.bPlay, bNext)]
        row.addStretch(); row.addWidget(self.buf); [row.addWidget(w) for w in (self.bSpd, bMini, bFs, self.bVol, self.vol, self.volL)]; cl.addLayout(row)
        c = QWidget(); l = QVBoxLayout(c); l.setContentsMargins(6, 0, 6, 6); l.setSpacing(0)
        self.welcome = Welcome(self); self.stack = QStackedLayout(); self.holder = QWidget(); self.holder.setLayout(self.stack)
        self.stack.addWidget(self.welcome); self.stack.addWidget(self.video); l.addWidget(self.holder, 1); self.setCentralWidget(c)
        # control bar = own frameless window above the main one (a video surface can draw over child widgets on Windows)
        self.ctl.setParent(self, Qt.Tool | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint | Qt.WindowDoesNotAcceptFocus)
        self.ctl.setAttribute(Qt.WA_TranslucentBackground, True); self.ctl.setAttribute(Qt.WA_StyledBackground, True); self.ctl.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.ctl.setWindowOpacity(1.0); self._cl = l
        self.ctlan = QPropertyAnimation(self.ctl, b"windowOpacity", self); self.ctlan.setDuration(220); self._ctl_target = True
        self.ctlan.finished.connect(lambda: None if self._ctl_target else self.ctl.hide())
        for wdg in (c, self.holder, self.welcome, self.video): wdg.setMouseTracking(True)
        self.holder.installEventFilter(self)
        for wdg in (self.video, self.welcome): wdg.setContextMenuPolicy(Qt.CustomContextMenu); wdg.customContextMenuRequested.connect(lambda pt, wdg=wdg: self.ctx_menu(wdg.mapToGlobal(pt)))
        self.devicesFound.connect(self.cast_choose); self.castDone.connect(self.cast_done); self.cast = cast.Cast(); self.casting = None; self.nowTitle = None; self.cover = None
        self.plw = QListWidget(); self.plw.itemDoubleClicked.connect(lambda i: self.play_idx(self.plw.row(i)))
        self.plw.setDragDropMode(QAbstractItemView.InternalMove); self.plw.setDefaultDropAction(Qt.MoveAction); self.curItem = None
        self.plw.model().rowsMoved.connect(lambda *a: self.sync_playlist())
        self.plw.setContextMenuPolicy(Qt.CustomContextMenu); self.plw.customContextMenuRequested.connect(self.pl_menu)
        self.dock = QDockWidget(tr("Playlist"), self)
        self.addDockWidget(Qt.RightDockWidgetArea, self.dock); self.dock.hide()
        self.osd = QLabel("", self.holder); self.osd.setStyleSheet("background:rgba(16,16,20,200);color:#fff;padding:6px 12px;border-radius:8px;font-size:16px")
        self.osd.move(16, 16); self.osd.hide(); self.osdT = QTimer(self, singleShot=True, interval=1500, timeout=self.osd.hide)
        self.subs = []; self.starts = []; self.subDelay = 0; self.subLabel = QLabel("", self.video); self.subLabel.setAlignment(Qt.AlignCenter); self.subLabel.setWordWrap(True)
        self.subLabel.setStyleSheet("background:rgba(0,0,0,150);color:#fff;font-size:22px;padding:4px 12px;border-radius:8px"); self.subLabel.hide()
        self.pop = QLabel(); self.pop.setWindowFlags(Qt.ToolTip); self.pop.setAlignment(Qt.AlignCenter)
        self.pop.setStyleSheet("background:#101014;color:#fff;border:1px solid #3a3a46;border-radius:8px;padding:4px")
        self.pm = QMediaPlayer(self); self.pm.setAudioOutput(None); self.psink = QVideoSink(self); self.pm.setVideoSink(self.psink)
        self.psink.videoFrameChanged.connect(self.pframe); self.pSrc = None; self.pTime = 0; self.pthumb = None
        self.pT = QTimer(self, singleShot=True, interval=120, timeout=lambda: self.pm.setPosition(self.pTime))
        self.pos.hovered.connect(self.preview); self.pos.left.connect(self.pop.hide)
        self.mini_on = False; self.drag = None
        self.vol.setValue(int(self.cfg.value("vol", 100)))
        self.mp.metaDataChanged.connect(self.on_meta); self.mp.mediaStatusChanged.connect(self.status_changed); self.mp.errorOccurred.connect(lambda e, m: self.say("Error: " + m))
        self.lib = QWidget(); ll = QVBoxLayout(self.lib); self.libFilter = QLineEdit(); self.libFilter.setPlaceholderText("Search library …")
        self.libList = QListWidget(); lb = self.lbAdd = QPushButton(tr("Add folder…")); lb.setProperty("pill", True); lb.clicked.connect(self.lib_add)
        ll.addWidget(lb); ll.addWidget(self.libFilter); ll.addWidget(self.libList)
        self.libFilter.textChanged.connect(lambda t: self.filter_list(self.libList, t)); self.libFiles = []
        self.libList.setContextMenuPolicy(Qt.CustomContextMenu); self.libList.customContextMenuRequested.connect(self.lib_menu)
        self.libList.itemDoubleClicked.connect(lambda i: (self.add([self.libFiles[self.libList.row(i)]]), self.play_idx(len(self.playlist)-1)))
        self.libDock = QDockWidget(tr("Library"), self); self.libDock.setWidget(self.lib); self.addDockWidget(Qt.RightDockWidgetArea, self.libDock); self.libDock.hide()
        self.scanner = Scanner(self); self.scanner.done.connect(self.lib_done)
        self.plFilter = QLineEdit(); self.plFilter.setPlaceholderText("Filter playlist / channels …")
        self.plFilter.textChanged.connect(lambda t: self.filter_list(self.plw, t))
        pw = QWidget(); pl = QVBoxLayout(pw); pl.addWidget(self.plFilter); pl.addWidget(self.plw); self.dock.setWidget(pw)
        self.setWindowIcon(QIcon(res("icon.png"))); self.apply_theme()
        self.upd = Updater(self); self.silent = True
        self.upd.found.connect(self.update_found); self.upd.none.connect(self.update_msg)
        self.upd.failed.connect(self.update_msg); self.upd.done.connect(self.update_ready)
        self.retranslate(); QApplication.instance().installEventFilter(self); QTimer.singleShot(0, self.place_ctl); QTimer.singleShot(600, self.media_keys)
        if self.cfg.value("libdirs", []): QTimer.singleShot(1500, self.lib_scan)
        if getattr(sys, "frozen", False) and self.cfg.value("autoupdate", "true") == "true": QTimer.singleShot(3000, self.upd.check)
        self.timer = QTimer(self, interval=200); self.timer.timeout.connect(self.tick); self.timer.start()

    def say(self, t): self.osd.setText(tr(t)); self.osd.adjustSize(); self.osd.show(); self.osd.raise_(); self.osdT.start()
    def act(self, menu, text, fn, key=None, checkable=False):
        a = QAction(tr(text), self); a.setCheckable(checkable); a.triggered.connect(lambda _=False: fn())
        menu.addAction(a)
        if key: a.setShortcut(QKeySequence(key)); self.addAction(a)
        return a
    def menus(self):
        mb = self.mbar; m = mb.addMenu(tr("Media"))
        self.act(m, "Open File…", self.open_files, "Ctrl+O"); self.act(m, "Open Folder…", self.open_folder, "Ctrl+F")
        self.act(m, "Open Network Share (SMB/FTP)…", self.open_share, "Ctrl+Shift+O")
        self.act(m, "Paste URL", self.paste_url, "Ctrl+V")
        self.act(m, "Open Network Stream / Livestream…", self.open_url, "Ctrl+N")
        self.act(m, "Open Playlist (M3U/PLS)…", self.open_playlist, "Ctrl+Shift+L"); self.act(m, "Save Playlist…", self.save_playlist)
        self.act(m, "Open Subtitle…", self.open_sub, "Ctrl+S")
        self.act(m, "Cast to TV…", self.cast_dialog, "Ctrl+Shift+C"); self.act(m, "Stop casting", self.cast_stop)
        self.recentM = m.addMenu(tr("Recent")); self.fill_recent(); m.addSeparator(); self.act(m, "Quit", self.close, "Ctrl+Q")
        p = mb.addMenu(tr("Playback"))
        for k, fn in (("MediaTogglePlayPause", self.toggle), ("MediaNext", self.next), ("MediaPrevious", lambda: self.play_idx(self.idx-1)), ("MediaStop", self.stop)):
            ka = QAction(self); ka.setShortcut(QKeySequence(getattr(Qt, "Key_" + k))); ka.triggered.connect(lambda _=False, fn=fn: fn()); self.addAction(ka)
        self.act(p, "Play/Pause", self.toggle, "Space"); self.act(p, "Stop", self.stop, "S")
        self.act(p, "Next", self.next, "N"); self.act(p, "Previous", lambda: self.play_idx(self.idx-1), "P")
        self.act(p, "Jump +10s", lambda: self.jump(10000), "Right"); self.act(p, "Jump -10s", lambda: self.jump(-10000), "Left")
        self.act(p, "Jump +1min", lambda: self.jump(60000), "Ctrl+Right"); self.act(p, "Jump -1min", lambda: self.jump(-60000), "Ctrl+Left")
        self.act(p, "Frame step", self.frame_step, "E")
        self.act(p, "Loop A-B", self.loop_ab, "L"); self.act(p, "Repeat mode", self.cycle_repeat, "R")
        sp = p.addMenu(tr("Speed"))
        for r in (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0): self.act(sp, f"{r}x", lambda r=r: self.set_rate(r))
        self.act(sp, "Faster", lambda: self.set_rate(self.mp.playbackRate()*1.25), "+"); self.act(sp, "Slower", lambda: self.set_rate(self.mp.playbackRate()/1.25), "-")
        self.act(sp, "Normal", lambda: self.set_rate(1.0), "=")
        a = mb.addMenu(tr("Audio"))
        self.act(a, "Volume up", lambda: self.vol.setValue(self.vol.value()+5), "Up"); self.act(a, "Volume down", lambda: self.vol.setValue(self.vol.value()-5), "Down")
        self.act(a, "Mute", self.mute, "M")
        self.audM = a.addMenu(tr("Audio Track")); self.audM.aboutToShow.connect(lambda: self.fill_tracks(self.audM, self.mp.audioTracks(), self.mp.activeAudioTrack(), self.mp.setActiveAudioTrack))
        v = mb.addMenu(tr("Video"))
        self.act(v, "Fullscreen", self.fullscreen, "F"); self.act(v, "Exit fullscreen", lambda: self.isFullScreen() and self.fullscreen(), "Esc")
        self.act(v, "Always on top", self.ontop, "Ctrl+T", True); self.act(v, "Snapshot", self.snap, "Shift+S")
        self.subM = v.addMenu(tr("Subtitle Track")); self.subM.aboutToShow.connect(self.fill_subs)
        asp = v.addMenu(tr("Aspect Ratio")); g = QActionGroup(self)
        for t, mode in (("Fit", Qt.KeepAspectRatio), ("Fill (crop)", Qt.KeepAspectRatioByExpanding), ("Stretch", Qt.IgnoreAspectRatio)):
            ac = self.act(asp, t, lambda mode=mode, t=t: (self.video.setAspectRatioMode(mode), self.say(t)), None, True); g.addAction(ac); ac.setChecked(t == "Fit")
        self.act(v, "Subtitle delay +100ms", lambda: self.sub_delay(100), "H"); self.act(v, "Subtitle delay -100ms", lambda: self.sub_delay(-100), "G")
        self.act(v, "Subtitles off/on", self.sub_toggle, "Shift+V")
        self.act(v, "Mini player", self.mini, "Ctrl+M")
        self.act(v, "Playlist", lambda: self.dock.setVisible(not self.dock.isVisible()), "Ctrl+L")
        self.act(v, "Library", lambda: self.libDock.setVisible(not self.libDock.isVisible()), "Ctrl+B")
        t = mb.addMenu(tr("Tools")); self.act(t, "Settings…", self.settings, "Ctrl+,")
        if sys.platform == "win32": self.act(t, "Set Raphplay as default app…", self.make_default)
        h = mb.addMenu(tr("Help"))
        self.act(h, "Check for Updates…", self.manual_update)
        au = self.act(h, "Check automatically at start", self.toggle_auto, None, True); au.setChecked(self.cfg.value("autoupdate", "true") == "true")
        self.act(h, tr("About (build {v})").format(v=VERSION), lambda: QMessageBox.information(self, "Raphplay", f"Raphplay build {VERSION}\n\n\u00a9 2026 RapHuhn2000\nAll rights reserved."))
    # ---- subtitles
    def load_subs_for(self, p):
        self.subs = []; self.subDelay = 0; self.subLabel.hide()
        if is_url(p): return
        base = os.path.splitext(p)[0]
        for ext in SUBS:
            for cand in (base + ext, base + ".en" + ext, base + ".de" + ext):
                if os.path.isfile(cand): return self.load_sub_file(cand, False)
    def load_sub_file(self, f, announce=True):
        try: self.subs = parse_subs(f); self.starts = [x[0] for x in self.subs]
        except Exception as e: return self.say(f"Subtitle error: {e}")
        if announce: self.say(f"Subtitles: {os.path.basename(f)}")
    def open_sub(self):
        f, _ = QFileDialog.getOpenFileName(self, "Subtitle", self.cfg.value("dir", ""), "Subtitles (*.srt *.vtt)")
        if f: self.load_sub_file(f)
    def sub_delay(self, ms): self.subDelay += ms; self.say(f"Subtitle delay {self.subDelay} ms")
    def sub_toggle(self):
        self.subLabel.setVisible(False); self.subsOff = not getattr(self, "subsOff", False); self.say("Subtitles off" if self.subsOff else "Subtitles on")
    def show_sub(self, t):
        if not self.subs or getattr(self, "subsOff", False): return self.subLabel.hide()
        t -= self.subDelay; i = bisect.bisect_right(self.starts, t) - 1; txt = ""
        for k in range(max(0, i-2), i+1):
            if k >= 0 and self.subs[k][0] <= t <= self.subs[k][1]: txt = self.subs[k][2]
        if not txt: return self.subLabel.hide()
        if self.subLabel.text() != txt: self.subLabel.setText(txt)
        w = int(self.video.width()*0.8); self.subLabel.setFixedWidth(w); self.subLabel.adjustSize()
        self.subLabel.move((self.video.width()-self.subLabel.width())//2, self.video.height()-self.subLabel.height()-36-(self.ctl.height()+24 if self._ctl_target else 0)); self.subLabel.show(); self.subLabel.raise_()
    # ---- seek preview
    def preview(self, ratio, gpos):
        n = self.mp.duration()
        if n <= 0: return
        t = int(ratio*n); self.pTime = t
        if self.pSrc: self.pT.start()
        txt = fmt(t); self.pop.setText(txt if self.pthumb is None or not self.pSrc else "")
        if self.pthumb is not None and self.pSrc: self.pop.setPixmap(self.pthumb); self.pop.setText("")
        self.pop.adjustSize(); self.pop.move(gpos.x()-self.pop.width()//2, gpos.y()-self.pop.height()-18); self.pop.show()
        self.pop.setToolTip(txt)
    def pframe(self, frame):
        if not frame.isValid() or not self.pop.isVisible(): return
        img = frame.toImage()
        if img.isNull(): return
        self.pthumb = QPixmap.fromImage(img.scaledToWidth(168, Qt.SmoothTransformation))
        pm = self.pthumb.copy(); pt = QPainter(pm); pt.setPen(Qt.white); pt.fillRect(0, pm.height()-20, pm.width(), 20, Qt.black)
        pt.drawText(pm.rect().adjusted(0, 0, 0, -2), Qt.AlignHCenter | Qt.AlignBottom, fmt(self.pTime)); pt.end(); self.pop.setPixmap(pm); self.pop.adjustSize()
    # ---- theme / settings
    def apply_theme(self):
        a, b = THEMES.get(self.cfg.value("theme", "Violet"), THEMES["Violet"])
        mode = self.cfg.value("mode", "Dark"); q = QSS
        for k, v in MODES.get(mode, {}).items(): q = q.replace(k, v)
        QApplication.instance().setStyleSheet(q.replace(BASE_ACCENT2[1:], b[1:]).replace(BASE_ACCENT[1:], a[1:]))
        self.tbar.refresh(mode); self.welcome.theme_changed()
    def settings(self):
        global LANG
        d = QDialog(self); d.setWindowTitle(tr("Settings")); f = QFormLayout(d)
        lg = QComboBox(); [lg.addItem(n, c) for c, n in i18n.LANGS]; lg.setCurrentIndex(lg.findData(LANG))
        th = QComboBox(); th.addItems(list(THEMES)); th.setCurrentText(self.cfg.value("theme", "Violet"))
        au = QCheckBox(tr("Check for updates at start")); au.setChecked(self.cfg.value("autoupdate", "true") == "true")
        sm = QComboBox(); sm.addItem(tr("Window"), "window"); sm.addItem(tr("Fullscreen"), "full"); sm.setCurrentIndex(max(0, sm.findData(self.cfg.value("startmode", "window"))))
        rs = QCheckBox(tr("Resume where I stopped")); rs.setChecked(self.cfg.value("resume", "true") == "true")
        md = QComboBox(); [md.addItem(tr(n), n) for n in ("Dark", "AMOLED black", "Light")]; md.setCurrentIndex(max(0, md.findData(self.cfg.value("mode", "Dark"))))
        mk = QCheckBox(tr("Global media keys")); mk.setChecked(self.cfg.value("mediakeys", "true") == "true")
        f.addRow(tr("Language"), lg); f.addRow(tr("Appearance"), md); f.addRow(tr("Accent colour"), th); f.addRow(tr("Open as"), sm); f.addRow(au); f.addRow(rs)
        if sys.platform == "win32":
            f.addRow(mk); db = QPushButton(tr("Set Raphplay as default app…")); db.setProperty("pill", True); db.setToolTip(tr("Registers Raphplay for all video and music files and opens the Windows page where you confirm it with one click.")); db.clicked.connect(self.make_default); f.addRow(db)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); f.addRow(bb)
        if d.exec():
            self.cfg.setValue("theme", th.currentText()); self.cfg.setValue("mode", md.currentData()); self.cfg.setValue("mediakeys", "true" if mk.isChecked() else "false"); self.media_keys(); self.cfg.setValue("autoupdate", "true" if au.isChecked() else "false"); self.cfg.setValue("resume", "true" if rs.isChecked() else "false"); self.cfg.setValue("startmode", sm.currentData())
            LANG = lg.currentData(); self.cfg.setValue("lang", LANG); self.apply_theme(); self.retranslate()
    def media_keys(self):
        if sys.platform != "win32": return
        on = self.cfg.value("mediakeys", "true") == "true"
        if on and not hasattr(self, "mk"): self.mk = MediaKeys(self); QApplication.instance().installNativeEventFilter(self.mk)
        if hasattr(self, "mk"): self.mk.register() if on else self.mk.unregister()
    def open_external(self, paths):
        start = len(self.playlist); self.add(paths)
        if len(self.playlist) > start: self.play_idx(start)
        self.showNormal() if self.isMinimized() else None; self.raise_(); self.activateWindow()
    def make_default(self):
        if QMessageBox.question(self, tr("Set Raphplay as default app…"), tr("Raphplay will be registered for all video, music and playlist files. Windows then opens its settings page: click \"Set default\" there and every media file opens with Raphplay.") + "\n\n" + tr("Continue?")) != QMessageBox.Yes: return
        try: register_defaults(); self.say("Registered - choose Raphplay in the Windows window")
        except Exception as e: self.say(f"Failed: {e}")
    # ---- mini player
    def mini(self):
        self.mini_on = not self.mini_on; m = self.mini_on
        if m: self.normalGeo = self.geometry()
        self.tbar.setVisible(not m); self.ctl_show(not m); self.dock.hide(); self.libDock.hide()
        self.setWindowFlag(Qt.WindowStaysOnTopHint, m); self.show()
        if m: self.resize(440, 250)
        else: self.setGeometry(self.normalGeo)
    def mousePressEvent(self, e):
        if self.mini_on and e.button() == Qt.LeftButton: self.drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
    def mouseMoveEvent(self, e):
        if self.mini_on and self.drag is not None and e.buttons() & Qt.LeftButton: self.move(e.globalPosition().toPoint() - self.drag)
    def mouseReleaseEvent(self, e): self.drag = None
    # ---- library / filter
    def filter_list(self, lw, text):
        t = text.lower()
        for i in range(lw.count()): lw.item(i).setHidden(t not in lw.item(i).text().lower())
    def lib_add(self):
        d = QFileDialog.getExistingDirectory(self, "Library folder", self.cfg.value("dir", ""))
        if d: self.cfg.setValue("libdirs", list(dict.fromkeys((self.cfg.value("libdirs", []) or []) + [d]))); self.lib_scan()
    def lib_scan(self): self.say("Scanning library …"); self.scanner.scan(self.cfg.value("libdirs", []) or [])
    def lib_done(self, files):
        self.libFiles = files; self.libList.clear()
        for f in files: self.libList.addItem(os.path.splitext(os.path.basename(f))[0])
        self.say(f"Library: {len(files)} files")
    def retranslate(self):
        for a in self.actions(): self.removeAction(a)
        self.mbar.clear(); self.menus(); self.mbar.adjustSize()
        for w, k in self.tips: w.setToolTip(tr(k))
        self.dock.setWindowTitle(tr("Playlist")); self.libDock.setWindowTitle(tr("Library"))
        self.plFilter.setPlaceholderText(tr("Filter playlist / channels …")); self.libFilter.setPlaceholderText(tr("Search library …")); self.lbAdd.setText(tr("Add folder…"))
        self.tbar.sync(); self.welcome.retranslate()
    def toggle_max(self): self.showNormal() if self.isMaximized() else self.showMaximized()
    def showEvent(self, e):
        super().showEvent(e)
        if hasattr(self, "ctl"): QTimer.singleShot(0, lambda: (self.place_ctl(), self.ctl.show() if self._ctl_target and not self.mini_on else None))
    def moveEvent(self, e):
        super().moveEvent(e)
        if hasattr(self, "ctl"): self.place_ctl()
    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self, "ctl"): self.place_ctl()
    def hideEvent(self, e):
        super().hideEvent(e)
        if hasattr(self, "ctl"): self.ctl.hide()
    def nativeEvent(self, et, msg):      # frameless window: let Windows resize it from the edges (also works over the video)
        if sys.platform == "win32" and et == b"windows_generic_MSG" and not (self.isMaximized() or self.isFullScreen()):
            import ctypes; from ctypes import wintypes
            m = wintypes.MSG.from_address(int(msg))
            if m.message == 0x84:        # WM_NCHITTEST
                x = ctypes.c_short(m.lParam & 0xFFFF).value; y = ctypes.c_short((m.lParam >> 16) & 0xFFFF).value
                d = self.devicePixelRatioF(); pt = self.mapFromGlobal(QPoint(int(x / d), int(y / d))); w, h, g = self.width(), self.height(), 8
                L, R, T, B = pt.x() < g, pt.x() >= w - g, pt.y() < g, pt.y() >= h - g
                code = 13 if T and L else 14 if T and R else 16 if B and L else 17 if B and R else 10 if L else 11 if R else 12 if T else 15 if B else 0
                if code: return True, code
        return super().nativeEvent(et, msg)
    def changeEvent(self, e):
        if e.type() == QEvent.WindowStateChange and hasattr(self, "tbar"):
            self.tbar.sync(); big = self.isMaximized() or self.isFullScreen(); self._cl.setContentsMargins(0, 0, 0, 0) if big else self._cl.setContentsMargins(6, 0, 6, 6)
            if self.isMinimized() and hasattr(self, "ctl"): self.ctl.hide()
        super().changeEvent(e)
    def edges_at(self, gp):
        e = Qt.Edge(0)
        if self.isMaximized() or self.isFullScreen(): return e
        p = self.mapFromGlobal(gp); w, h, m = self.width(), self.height(), 6
        if p.x() < m: e |= Qt.LeftEdge
        if p.x() >= w-m: e |= Qt.RightEdge
        if p.y() < m: e |= Qt.TopEdge
        if p.y() >= h-m: e |= Qt.BottomEdge
        return e
    def toggle_auto(self): self.cfg.setValue("autoupdate", "false" if self.cfg.value("autoupdate", "true") == "true" else "true")
    def manual_update(self):
        if not getattr(sys, "frozen", False): return self.say("Updates work in the installed .exe only")
        self.silent = False; self.say("Checking for updates …"); self.upd.check()
    def update_msg(self, m):
        if not self.silent: self.say(m)
        self.silent = True
    def update_found(self, build, name, url):
        self.silent = True
        if QMessageBox.question(self, tr("Update available"), tr("{n} is available (you have build {v}).").format(n=name, v=VERSION) + "\n" + tr("Install now? Raphplay restarts afterwards.")) == QMessageBox.Yes:
            self.say("Downloading update …"); self.upd.download(url)
    def update_ready(self, path):
        self.save_pos(); apply_update(path); QApplication.quit()
    def load_source(self, p):
        self.mp.setSource(QUrl(p) if is_url(p) else QUrl.fromLocalFile(p)); self.mp.play()
    def paste_url(self):
        t = QApplication.clipboard().text().strip()
        if is_url(t): self.open_external([t])
        else: self.say("Paste URL")
    # ---- queue / context menus
    def insert_at(self, pos, p, title=""):
        it = QListWidgetItem(title or title_of(p)); it.setData(Qt.UserRole, p)
        pos = max(0, min(pos, len(self.playlist))); self.playlist.insert(pos, p); self.plw.insertItem(pos, it)
        if self.idx >= 0 and pos <= self.idx: self.idx += 1
        return pos
    def sync_playlist(self):
        self.playlist = [self.plw.item(k).data(Qt.UserRole) for k in range(self.plw.count())]
        if self.curItem is not None:
            try:
                r = self.plw.row(self.curItem)
                if r >= 0: self.idx = r
            except RuntimeError: pass
    def move_next(self, r):
        if self.idx < 0 or r == self.idx: return
        it = self.plw.takeItem(r); path = self.playlist.pop(r)
        if r < self.idx: self.idx -= 1
        self.plw.insertItem(self.idx + 1, it); self.playlist.insert(self.idx + 1, path); self.say("Play next")
    def remove_row(self, r):
        self.plw.takeItem(r); del self.playlist[r]
        if r < self.idx: self.idx -= 1
        elif r == self.idx: self.idx = r - 1; self.curItem = None
    def clear_pl(self): self.stop(); self.playlist.clear(); self.plw.clear(); self.idx = -1; self.curItem = None
    def pl_menu(self, pos):
        it = self.plw.itemAt(pos); m = QMenu(self)
        if it is not None:
            r = self.plw.row(it); m.addAction(tr("Play"), lambda: self.play_idx(r)); m.addAction(tr("Play next"), lambda: self.move_next(r)); m.addAction(tr("Remove"), lambda: self.remove_row(r)); m.addSeparator()
        m.addAction(tr("Clear playlist"), self.clear_pl); m.exec(self.plw.mapToGlobal(pos))
    def lib_menu(self, pos):
        it = self.libList.itemAt(pos)
        if it is None: return
        path = self.libFiles[self.libList.row(it)]; m = QMenu(self)
        m.addAction(tr("Play"), lambda: (self.insert_at(len(self.playlist), path), self.play_idx(len(self.playlist)-1)))
        m.addAction(tr("Play next"), lambda: (self.insert_at(self.idx + 1, path), self.say("Play next")))
        m.addAction(tr("Add to queue"), lambda: (self.insert_at(len(self.playlist), path), self.say("Add to queue"))); m.exec(self.libList.mapToGlobal(pos))
    def ctx_menu(self, gpos):
        m = QMenu(self); a = m.addAction
        a(tr("Play/Pause"), self.toggle); a(tr("Stop"), self.stop); a(tr("Next"), self.next); a(tr("Previous"), lambda: self.play_idx(self.idx-1)); m.addSeparator()
        sp = m.addMenu(tr("Speed"))
        for r in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0): sp.addAction(f"{r}x", lambda r=r: self.set_rate(r))
        self.fill_tracks(m.addMenu(tr("Audio Track")), self.mp.audioTracks(), self.mp.activeAudioTrack(), self.mp.setActiveAudioTrack)
        self.fill_tracks(m.addMenu(tr("Subtitle Track")), self.mp.subtitleTracks(), self.mp.activeSubtitleTrack(), self.mp.setActiveSubtitleTrack, True)
        m.addSeparator(); a(tr("Fullscreen"), self.fullscreen); a(tr("Mini player"), self.mini); a(tr("Snapshot"), self.snap)
        a(tr("Cast to TV…"), self.cast_dialog); a(tr("Playlist"), lambda: self.dock.setVisible(not self.dock.isVisible())); m.exec(gpos)
    # ---- cast
    def cast_dialog(self):
        if self.idx < 0: return self.say("Open a file first")
        self.say("Searching for TVs …"); threading.Thread(target=lambda: self.devicesFound.emit(cast.discover()), daemon=True).start()
    def cast_choose(self, devs):
        if not devs: return self.say("No TV found. Is it on and in the same network?")
        names = [d["name"] for d in devs]; n, ok = QInputDialog.getItem(self, tr("Cast to TV…"), tr("Choose a TV"), names, 0, False)
        if not ok: return
        dev = devs[names.index(n)]; path = self.playlist[self.idx]; title = self.plw.item(self.idx).text(); pos = self.mp.position(); self.mp.pause()
        def go():
            try:
                self.cast.start(dev, path, title, is_url(path))
                if pos > 5000: time.sleep(1.5); self.cast.seek(pos)
                self.castDone.emit(dev["name"])
            except Exception as e: self.castDone.emit("!" + str(e))
        threading.Thread(target=go, daemon=True).start()
    def cast_done(self, r):
        if r.startswith("!"): self.casting = None; self.say(tr("Cast failed") + ": " + r[1:])
        else: self.casting = r; self.say(tr("Casting to") + " " + r)
    def cast_stop(self):
        if self.casting: threading.Thread(target=self.cast.stop, daemon=True).start(); self.casting = None; self.say("Stop casting")
    # ---- cover art / tags
    def on_meta(self):
        md = self.mp.metaData(); img = md.value(QMediaMetaData.CoverArtImage)
        if not isinstance(img, QImage) or img.isNull(): img = md.value(QMediaMetaData.ThumbnailImage)
        self.cover = QPixmap.fromImage(img) if isinstance(img, QImage) and not img.isNull() else None
        title = md.stringValue(QMediaMetaData.Title); artist = md.stringValue(QMediaMetaData.ContributingArtist) or md.stringValue(QMediaMetaData.AlbumArtist)
        self.nowTitle = (f"{artist} – {title}" if artist and title else title) or None
    # ---- floating control bar
    def place_ctl(self):
        hw, hh = self.holder.width(), self.holder.height(); w = min(hw - 40, 1180); h = self.ctl.sizeHint().height(); o = self.holder.mapToGlobal(QPoint(0, 0))
        self.ctl.setGeometry(o.x() + (hw - w)//2, o.y() + hh - h - 18, w, h)
        if self.ctl.isVisible(): self.ctl.raise_()
    def ctl_show(self, show):
        if self.mini_on: show = False
        if show == self._ctl_target: return
        self._ctl_target = show
        if show: self.ctl.show(); self.place_ctl()
        self.ctlan.stop(); self.ctlan.setStartValue(self.ctl.windowOpacity()); self.ctlan.setEndValue(1.0 if show else 0.0); self.ctlan.start()
    def fill_recent(self):
        self.recentM.clear()
        for p in self.cfg.value("recent", []) or []: self.act(self.recentM, title_of(p), lambda p=p: self.add([p]))
    def fill_tracks(self, menu, tracks, cur, setter, off=False):
        menu.clear()
        if off: a = self.act(menu, "Off", lambda: setter(-1), None, True); a.setChecked(cur < 0)
        for i, t in enumerate(tracks):
            from PySide6.QtMultimedia import QMediaMetaData
            name = t.stringValue(QMediaMetaData.Language) or t.stringValue(QMediaMetaData.Title) or f"Track {i+1}"
            a = self.act(menu, str(name), lambda i=i: setter(i), None, True); a.setChecked(i == cur)
    def fill_subs(self): self.fill_tracks(self.subM, self.mp.subtitleTracks(), self.mp.activeSubtitleTrack(), self.mp.setActiveSubtitleTrack, True)
    def mute(self): self.ao.setMuted(not self.ao.isMuted()); self.bVol.setIcon(icon("mute" if self.ao.isMuted() else "vol")); self.say("Mute" if self.ao.isMuted() else "Sound on")

    def add(self, paths):
        for p in paths:
            p = norm(p)
            if os.path.isdir(p):
                for f in sorted(os.listdir(p)):
                    if f.lower().endswith(EXTS + PLS): self._add1(os.path.join(p, f))
            else: self._add1(p)
        if self.idx < 0 and self.playlist: self.play_idx(0)
    def _add1(self, p, title=""):
        p = norm(p)
        if p.lower().endswith(PLS) and (os.path.isfile(p)):
            try:
                for q, t in read_playlist(p): self._add1(q, t)
                return
            except OSError: pass
        self.insert_at(len(self.playlist), p, title)
    def open_files(self):
        f, _ = QFileDialog.getOpenFileNames(self, "Open", self.cfg.value("dir", ""), "Media (*" + " *".join(EXTS) + ");;All (*.*)")
        if f: self.cfg.setValue("dir", os.path.dirname(f[0])); self.add(f)
    def open_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Folder", self.cfg.value("dir", ""))
        if d: self.cfg.setValue("dir", d); self.add([d])
    def open_url(self):
        u, ok = QInputDialog.getText(self, "Network Stream / Livestream", "http, m3u8, rtsp, rtmp, udp …:")
        if ok and u.strip(): self.add([u])
    def open_share(self):
        u, ok = QInputDialog.getText(self, "Network Share", "\\\\server\\share  or  ftp://server/folder:")
        if not (ok and u.strip()): return
        u = norm(u)
        if os.path.isdir(u): self.cfg.setValue("dir", u); self.add([u]); self.say("Share loaded")
        elif os.path.isfile(u) or is_url(u): self.add([u])
        else: self.say("Share not reachable")
    def open_playlist(self):
        f, _ = QFileDialog.getOpenFileName(self, "Playlist", self.cfg.value("dir", ""), "Playlists (*.m3u *.m3u8 *.pls)")
        if f: self.add([f])
    def save_playlist(self):
        f, _ = QFileDialog.getSaveFileName(self, "Save Playlist", "playlist.m3u8", "M3U (*.m3u8 *.m3u)")
        if f:
            with open(f, "w", encoding="utf-8") as fh: fh.write("#EXTM3U\n" + "\n".join(self.playlist) + "\n")

    def play_idx(self, i):
        if not 0 <= i < len(self.playlist): return
        self.save_pos(); self.idx = i; p = self.playlist[i]; self.ab = [None, None]; self.bAB.setText("A-B"); self.bAB.setChecked(False)
        self.plw.setCurrentRow(i); self.curItem = self.plw.item(i); self.nowTitle = None; self.cover = None; self._wl = 0
        self.load_source(p)
        self.setWindowTitle(f"{self.plw.item(i).text()} - Raphplay"); self.load_subs_for(p)
        self.pm.setSource(QUrl.fromLocalFile(p) if not is_url(p) else QUrl()); self.pSrc = None if is_url(p) else p; self.pm.pause()
        rec = [x for x in (self.cfg.value("recent", []) or []) if x != p]; self.cfg.setValue("recent", ([p] + rec)[:10]); self.fill_recent()
        last = self.cfg.value("pos/" + p) if self.cfg.value("resume", "true") == "true" else None
        self.pending_seek = int(float(last)) if last and float(last) > 5000 else None
    def status_changed(self, s):
        if s == QMediaPlayer.LoadedMedia and self.pending_seek: self.mp.setPosition(self.pending_seek); self.pending_seek = None
        if s == QMediaPlayer.EndOfMedia:
            if self.repeat == 2: self.play_idx(self.idx)
            elif self.idx+1 < len(self.playlist) or self.shuffle: self.next()
            elif self.repeat == 1: self.play_idx(0)
    def save_pos(self):
        if 0 <= self.idx < len(self.playlist):
            t, n = self.mp.position(), self.mp.duration(); k = "pos/" + self.playlist[self.idx]
            if t > 0 and n > 0 and t < n - 10000: self.cfg.setValue(k, t)
            else: self.cfg.remove(k)
    def next(self):
        if self.shuffle and len(self.playlist) > 1: self.play_idx(random.choice([i for i in range(len(self.playlist)) if i != self.idx]))
        else: self.play_idx(self.idx+1)
    def toggle(self):
        if self.idx < 0: return self.open_files()
        if self.casting: return threading.Thread(target=self.cast.toggle, daemon=True).start()
        if self.mp.playbackState() == QMediaPlayer.PlayingState: self.mp.pause()
        elif self.mp.mediaStatus() == QMediaPlayer.EndOfMedia: self.play_idx(self.idx)
        else: self.mp.play()
    def stop(self): self.save_pos(); self.mp.stop()
    def jump(self, ms): self.mp.setPosition(max(0, self.mp.position()+ms)); self.say(("+" if ms > 0 else "") + f"{ms//1000}s")
    def frame_step(self): self.mp.pause(); self.mp.setPosition(self.mp.position()+40)
    def set_rate(self, r): r = max(0.25, min(4.0, r)); self.mp.setPlaybackRate(r); self.bSpd.setText(f"{r:g}x"); self.say(f"Speed {r:g}x")
    def rate_menu(self):
        m = QMenu(self)
        for r in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0): m.addAction(f"{r}x", lambda r=r: self.set_rate(r))
        m.exec(self.bSpd.mapToGlobal(self.bSpd.rect().topLeft()))
    def seek(self): self.mp.setPosition(int(self.pos.value()/1000*self.mp.duration())); self.seeking = False
    def loop_ab(self):
        t = self.mp.position()
        if self.ab[0] is None: self.ab[0] = t; self.bAB.setText("A-…"); self.bAB.setChecked(True); self.say("Loop A set")
        elif self.ab[1] is None: self.ab[1] = t; self.bAB.setText("A-B ✓"); self.say("Loop A-B on")
        else: self.ab = [None, None]; self.bAB.setText("A-B"); self.bAB.setChecked(False); self.say("Loop off")
    def cycle_repeat(self): self.repeat = (self.repeat+1) % 3; self.bRep.setChecked(self.repeat > 0); self.bRep.setText(["", "", "1"][self.repeat])
    def set_shuffle(self): self.shuffle = self.bShuf.isChecked(); self.say("Shuffle " + ("on" if self.shuffle else "off"))
    def ontop(self):
        self.setWindowFlag(Qt.WindowStaysOnTopHint, not bool(self.windowFlags() & Qt.WindowStaysOnTopHint)); self.show()
    def snap(self):
        img = self.mp.videoSink().videoFrame().toImage() if self.mp.videoSink() else None
        if img is None or img.isNull(): return self.say("No frame")
        d = os.path.join(os.path.expanduser("~"), "Pictures"); os.makedirs(d, exist_ok=True)
        img.save(os.path.join(d, f"raphplay_{fmt(self.mp.position()).replace(':','-')}.png")); self.say("Snapshot saved")
    def fullscreen(self):
        fs = not self.isFullScreen(); self.tbar.setVisible(not fs); self.dock.setVisible(False); self.libDock.setVisible(False); self.ctl_show(True)
        self.showFullScreen() if fs else (self.showNormal(), self.video.unsetCursor())
    def tick(self):
        pl = self.mp.playbackState() == QMediaPlayer.PlayingState
        self.bPlay.setIcon(self.icPause if pl else self.icPlay)
        n = self.mp.duration(); t = self.mp.position(); live = n <= 0 and self.mp.mediaStatus() in (QMediaPlayer.LoadedMedia, QMediaPlayer.BufferedMedia, QMediaPlayer.BufferingMedia) and self.idx >= 0
        self.live.setVisible(live); self.pos.setEnabled(not live)
        self.buf.setText(tr("Buffering …") if self.mp.mediaStatus() in (QMediaPlayer.LoadingMedia, QMediaPlayer.StalledMedia, QMediaPlayer.BufferingMedia) else "")
        if not self.seeking and not live and n > 0: self.pos.setValue(int(t/n*1000))
        self.tl.setText(fmt(t)); self.tr.setText("LIVE" if live else fmt(n))
        vis = self.mp.hasVideo() and self.mp.playbackState() != QMediaPlayer.StoppedState and self.idx >= 0
        if vis != (self.stack.currentWidget() is self.video) or not hasattr(self, "_wl"):
            self.stack.setCurrentWidget(self.video if vis else self.welcome); self.osd.raise_()
        want = None if (vis or self.idx < 0 or self.mp.playbackState() == QMediaPlayer.StoppedState) else (self.nowTitle or self.plw.item(self.idx).text())
        key = (want, id(self.cover))
        if getattr(self, "_wl", 0) != key: self._wl = key; self.welcome.set_playing(want, self.cover)
        self.show_sub(t)
        if self.ab[1] is not None and t >= self.ab[1]: self.mp.setPosition(self.ab[0])
        cp = QCursor.pos()
        if cp != getattr(self, "_cp", None):
            self._cp = cp
            if self.isActiveWindow() and self.frameGeometry().contains(cp): self.idle = 0; self.ctl_show(True); self.video.unsetCursor()
        self.idle += 1
        if vis and pl and self.idle > 15 and not self.ctl.underMouse() and not self.seeking and QApplication.activePopupWidget() is None:
            self.ctl_show(False); self.video.setCursor(Qt.BlankCursor)
        elif not (vis and pl): self.ctl_show(True)
    def eventFilter(self, o, e):
        t = e.type()
        if o is self.holder and t == QEvent.Resize: self.place_ctl()
        if t in (QEvent.MouseMove, QEvent.MouseButtonPress) and isinstance(o, QWidget) and o.window() is self and not self.mini_on * 0:
            ed = self.edges_at(e.globalPosition().toPoint())
            if t == QEvent.MouseMove and not e.buttons():
                cur = None
                if ed in (Qt.LeftEdge, Qt.RightEdge): cur = Qt.SizeHorCursor
                elif ed in (Qt.TopEdge, Qt.BottomEdge): cur = Qt.SizeVerCursor
                elif ed in (Qt.LeftEdge | Qt.TopEdge, Qt.RightEdge | Qt.BottomEdge): cur = Qt.SizeFDiagCursor
                elif ed in (Qt.RightEdge | Qt.TopEdge, Qt.LeftEdge | Qt.BottomEdge): cur = Qt.SizeBDiagCursor
                if cur and not getattr(self, "_ovr", False): QApplication.setOverrideCursor(cur); self._ovr = True
                elif not cur and getattr(self, "_ovr", False): QApplication.restoreOverrideCursor(); self._ovr = False
            elif t == QEvent.MouseButtonPress and e.button() == Qt.LeftButton and ed and self.windowHandle():
                self.windowHandle().startSystemResize(ed); return True
        if t == QEvent.MouseMove and isinstance(o, QWidget) and o.window() is self:
            self.idle = 0; self.ctl_show(True); self.video.unsetCursor()
        return super().eventFilter(o, e)
    def wheelEvent(self, e): self.vol.setValue(self.vol.value() + (5 if e.angleDelta().y() > 0 else -5))
    def mouseDoubleClickEvent(self, e): self.mini() if self.mini_on else self.fullscreen()
    def closeEvent(self, e):
        self.save_pos(); self.mp.stop()
        if hasattr(self, "mk"): self.mk.unregister()
        if self.casting: self.cast.stop()
        super().closeEvent(e)
    def dragEnterEvent(self, e): e.acceptProposedAction()
    def dropEvent(self, e):
        fs = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        for f in fs:
            if f.lower().endswith(SUBS): self.load_sub_file(f)
        self.add([f for f in fs if not f.lower().endswith(SUBS)])

if __name__ == "__main__":
    app = QApplication(sys.argv); app.setStyleSheet(QSS)
    for eff in (Qt.UI_FadeMenu, Qt.UI_AnimateMenu, Qt.UI_AnimateCombo, Qt.UI_FadeTooltip, Qt.UI_AnimateTooltip): app.setEffectEnabled(eff, True)
    paths = [a if is_url(a) else os.path.abspath(a) for a in sys.argv[1:]]
    sock = QLocalSocket(); sock.connectToServer("raphplay-instance")
    if sock.waitForConnected(300):   # already running: hand the files over and quit
        sock.write(("\n".join(paths) + "\n").encode("utf-8")); sock.flush(); sock.waitForBytesWritten(1000); sys.exit(0)
    w = Player(); w.setWindowOpacity(0.0)
    scr = app.primaryScreen(); g = scr.availableGeometry()
    w.setScreen(scr); w.move(g.center() - w.rect().center())          # always open on the main display
    w.show()
    if w.cfg.value("startmode", "window") == "full": QTimer.singleShot(0, lambda: (w.setScreen(scr), w.fullscreen()))
    fade = QPropertyAnimation(w, b"windowOpacity", w); fade.setDuration(300); fade.setStartValue(0.0); fade.setEndValue(1.0); fade.start()
    QLocalServer.removeServer("raphplay-instance"); srv = QLocalServer(); srv.listen("raphplay-instance")
    def on_conn():
        c = srv.nextPendingConnection()
        def read():
            data = bytes(c.readAll()).decode("utf-8", "ignore"); w.open_external([x for x in data.split("\n") if x.strip()])
        c.readyRead.connect(read)
    srv.newConnection.connect(on_conn)
    if paths: w.add(paths)
    sys.exit(app.exec())
