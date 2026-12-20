"""Raphplay - media player."""
import sys, os, bisect, random, re, json, subprocess, tempfile, threading, urllib.parse, urllib.request
from PySide6.QtCore import Qt, QTimer, QSettings, QEvent, QUrl, QObject, Signal, QByteArray, QPoint, QSize
from PySide6.QtGui import QAction, QActionGroup, QKeySequence, QIcon, QPixmap, QPainter, QImage
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput, QVideoSink
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QSlider, QLabel, QFileDialog, QStyle, QDockWidget, QListWidget, QInputDialog, QMenu, QMessageBox, QLineEdit, QDialog, QCheckBox, QComboBox, QFormLayout, QDialogButtonBox)

QSS = """
QMainWindow,QWidget{background:#24242c;color:#e8e8ee;font-family:'Segoe UI';font-size:13px;}
QMenuBar{background:#101014;} QMenuBar::item{padding:6px 10px;border-radius:8px} QMenuBar::item:selected{background:#33333d}
QMenu{background:#1b1b22;border:1px solid #3a3a46;padding:4px;border-radius:8px} QMenu::item{padding:6px 24px;border-radius:6px}
QMenu::item:selected{background:#33333d} QMenu::separator{height:1px;background:#3a3a46;margin:4px 8px}
QPushButton{background:transparent;border:none;min-width:20px;min-height:20px;padding:6px;border-radius:8px}
QPushButton:hover{background:#33333d} QPushButton:pressed,QPushButton:checked{background:#7c5cff}
QSlider::groove:horizontal{height:4px;background:#3a3a46;border-radius:2px}
QSlider::sub-page:horizontal{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #7c5cff,stop:1 #c084fc);border-radius:2px}
QSlider::handle:horizontal{background:#fff;width:12px;margin:-5px 0;border-radius:6px}
QSlider::handle:horizontal:hover{background:#7c5cff}
QDockWidget::title{background:#101014;padding:6px}
QListWidget{background:#15151a;border:none} QListWidget::item{padding:6px;border-radius:6px}
QListWidget::item:selected{background:#7c5cff;color:#fff}
QToolTip{background:#1b1b22;color:#e8e8ee;border:1px solid #3a3a46}
#ctl{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #1d1d26,stop:1 #14141a);border-top:1px solid #3a3a46}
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
            asset = next(a for a in d["assets"] if a["name"].lower().endswith(".exe"))
            if build > int(VERSION): self.found.emit(build, d["name"], asset["browser_download_url"])
            else: self.none.emit("Raphplay is up to date.")
        except Exception as e:
            self.failed.emit(f"Update check failed: {e}")
    def download(self, url):
        threading.Thread(target=self._download, args=(url,), daemon=True).start()
    def _download(self, url):
        try:
            dst = os.path.join(tempfile.gettempdir(), "Raphplay_update.exe")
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

def apply_update(new_exe):
    """Replace the running exe after it exits, then restart it."""
    cur = sys.executable
    bat = os.path.join(tempfile.gettempdir(), "raphplay_update.bat")
    with open(bat, "w") as f:
        f.write(f'@echo off\r\nping 127.0.0.1 -n 3 >nul\r\n:retry\r\nmove /y "{new_exe}" "{cur}" >nul 2>&1\r\nif errorlevel 1 (ping 127.0.0.1 -n 2 >nul & goto retry)\r\nstart "" "{cur}"\r\ndel "%~f0"\r\n')
    subprocess.Popen(["cmd", "/c", bat], creationflags=0x08000000, close_fds=True)

ICONS = {
    "play": "M8 5v14l11-7z", "pause": "M6 5h4v14H6zM14 5h4v14h-4z", "stop": "M6 6h12v12H6z",
    "prev": "M6 6h2v12H6zM9.5 12l8.5 6V6z", "next": "M16 6h2v12h-2zM6 18l8.5-6L6 6z",
    "full": "M5 5h5v2H7v3H5zM14 5h5v5h-2V7h-3zM5 14h2v3h3v2H5zM17 14h2v5h-5v-2h3z",
    "mini": "M4 6h16v12H4zM6 8v8h12V8z M12 11h6v5h-6z", "list": "M4 6h16v2H4zM4 11h16v2H4zM4 16h16v2H4z",
    "shuffle": "M16 4h5v5l-2-2-4 4-1.5-1.5 4-4zM3 6h4l9 12h3l-2 2 1.4 1.4L21 18l-3.6-3.4L16 16l-2-2.7L7 6H3zM3 17h4l2-2.7 1.4 1.8L8 19H3z",
}
def icon(name, color="#e8e8ee"):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="{color}" fill-rule="evenodd" d="{ICONS[name]}"/></svg>'
    pm = QPixmap(48, 48); pm.fill(Qt.transparent); pt = QPainter(pm); QSvgRenderer(QByteArray(svg.encode())).render(pt); pt.end()
    return QIcon(pm)
def res(name): return os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), name)

THEMES = {"Violet": ("#7c5cff", "#c084fc"), "Orange": ("#ff7a00", "#ffb454"), "Teal": ("#14b8a6", "#5eead4"), "Rose": ("#ec4899", "#f9a8d4")}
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
    for e in EXTS:
        setv(r"Software\Raphplay\Capabilities\FileAssociations", e, "Raphplay.Media")
        setv(r"Software\Classes\\" + e + r"\OpenWithProgids", "Raphplay.Media", "")
    setv(r"Software\RegisteredApplications", "Raphplay", r"Software\Raphplay\Capabilities")
    os.startfile("ms-settings:defaultapps")

PLS = (".m3u", ".m3u8", ".pls")
STREAMS = ("http://", "https://", "rtsp://", "rtmp://", "rtp://", "udp://", "mms://", "srt://", "ftp://")
EXTS = (".mp4",".mkv",".avi",".mov",".webm",".wmv",".flv",".m4v",".ts",".mp3",".flac",".wav",".ogg",".m4a",".aac",".opus")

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
    def __init__(self):
        super().__init__()
        self.cfg = QSettings("Raphplay", "Raphplay")
        self.setWindowTitle("Raphplay"); self.resize(1100, 680); self.setAcceptDrops(True)
        self.mp = QMediaPlayer(self); self.ao = QAudioOutput(self); self.mp.setAudioOutput(self.ao)
        self.playlist = []; self.idx = -1; self.seeking = False; self.ab = [None, None]
        self.repeat = 0; self.shuffle = False; self.idle = 0; self.pending_seek = None
        self.video = QVideoWidget(); self.video.setStyleSheet("background:#000"); self.mp.setVideoOutput(self.video)
        self.video.setMouseTracking(True)
        st = self.style()
        def btn(ic, tip, fn, checkable=False):
            b = QPushButton(); b.setIcon(icon(ic)); b.setIconSize(QSize(20, 20)); b.setToolTip(tip); b.setCheckable(checkable); b.clicked.connect(fn); return b
        self.icPlay, self.icPause = icon("play"), icon("pause")
        self.bPlay = btn("play", "Play/Pause (Space)", self.toggle)
        bStop = btn("stop", "Stop (S)", self.stop)
        bPrev = btn("prev", "Previous (P)", lambda: self.play_idx(self.idx-1))
        bNext = btn("next", "Next (N)", self.next)
        bFs = btn("full", "Fullscreen (F)", self.fullscreen); bMini = btn("mini", "Mini player (Ctrl+M)", self.mini)
        self.bShuf = btn("shuffle", "Shuffle", self.set_shuffle, True)
        self.bRep = QPushButton("⟲ off"); self.bRep.setToolTip("Repeat (R)"); self.bRep.clicked.connect(self.cycle_repeat)
        self.bAB = QPushButton("A-B"); self.bAB.setToolTip("Loop A-B (L)"); self.bAB.clicked.connect(self.loop_ab)
        self.bSpd = QPushButton("1x"); self.bSpd.setToolTip("Speed"); self.bSpd.clicked.connect(self.rate_menu)
        self.pos = SeekSlider(); self.pos.setRange(0, 1000)
        self.pos.sliderPressed.connect(lambda: setattr(self, "seeking", True)); self.pos.sliderReleased.connect(self.seek)
        self.tl = QLabel("00:00"); self.tr = QLabel("00:00")
        self.live = QLabel("● LIVE"); self.live.setStyleSheet("color:#ff4d5e;font-weight:600"); self.live.hide()
        self.buf = QLabel(""); self.buf.setStyleSheet("color:#8c88a8")
        self.vol = QSlider(Qt.Horizontal); self.vol.setRange(0, 100); self.vol.setFixedWidth(110)
        self.volL = QLabel("100%"); self.volL.setFixedWidth(40)
        self.vol.valueChanged.connect(lambda v: (self.ao.setVolume(v/100), self.volL.setText(f"{v}%"), self.cfg.setValue("vol", v)))
        sr = QHBoxLayout(); [sr.addWidget(w) for w in (self.tl, self.pos, self.tr, self.live)]
        self.ctl = QWidget(); self.ctl.setObjectName("ctl"); cl = QVBoxLayout(self.ctl); cl.setContentsMargins(12, 6, 12, 8); cl.addLayout(sr)
        row = QHBoxLayout(); [row.addWidget(w) for w in (self.bPlay, bStop, bPrev, bNext, self.bShuf, self.bRep, self.bAB, self.bSpd)]
        row.addStretch(); row.addWidget(self.buf); [row.addWidget(w) for w in (bMini, bFs, self.vol, self.volL)]; cl.addLayout(row)
        c = QWidget(); l = QVBoxLayout(c); l.setContentsMargins(0, 0, 0, 0); l.setSpacing(0)
        l.addWidget(self.video, 1); l.addWidget(self.ctl); self.setCentralWidget(c)
        self.plw = QListWidget(); self.plw.itemDoubleClicked.connect(lambda i: self.play_idx(self.plw.row(i)))
        self.dock = QDockWidget("Playlist", self)
        self.addDockWidget(Qt.RightDockWidgetArea, self.dock); self.dock.hide()
        self.osd = QLabel("", self.video); self.osd.setStyleSheet("background:rgba(16,16,20,200);color:#fff;padding:6px 12px;border-radius:8px;font-size:16px")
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
        self.mp.mediaStatusChanged.connect(self.status_changed); self.mp.errorOccurred.connect(lambda e, m: self.say("Error: " + m))
        self.lib = QWidget(); ll = QVBoxLayout(self.lib); self.libFilter = QLineEdit(); self.libFilter.setPlaceholderText("Search library …")
        self.libList = QListWidget(); lb = QPushButton("Add folder…"); lb.clicked.connect(self.lib_add)
        ll.addWidget(lb); ll.addWidget(self.libFilter); ll.addWidget(self.libList)
        self.libFilter.textChanged.connect(lambda t: self.filter_list(self.libList, t)); self.libFiles = []
        self.libList.itemDoubleClicked.connect(lambda i: (self.add([self.libFiles[self.libList.row(i)]]), self.play_idx(len(self.playlist)-1)))
        self.libDock = QDockWidget("Library", self); self.libDock.setWidget(self.lib); self.addDockWidget(Qt.RightDockWidgetArea, self.libDock); self.libDock.hide()
        self.scanner = Scanner(self); self.scanner.done.connect(self.lib_done)
        self.plFilter = QLineEdit(); self.plFilter.setPlaceholderText("Filter playlist / channels …")
        self.plFilter.textChanged.connect(lambda t: self.filter_list(self.plw, t))
        pw = QWidget(); pl = QVBoxLayout(pw); pl.addWidget(self.plFilter); pl.addWidget(self.plw); self.dock.setWidget(pw)
        self.setWindowIcon(QIcon(res("icon.png"))); self.apply_theme()
        self.upd = Updater(self); self.silent = True
        self.upd.found.connect(self.update_found); self.upd.none.connect(self.update_msg)
        self.upd.failed.connect(self.update_msg); self.upd.done.connect(self.update_ready)
        self.menus(); QApplication.instance().installEventFilter(self)
        if self.cfg.value("libdirs", []): QTimer.singleShot(1500, self.lib_scan)
        if getattr(sys, "frozen", False) and self.cfg.value("autoupdate", "true") == "true": QTimer.singleShot(3000, self.upd.check)
        self.timer = QTimer(self, interval=200); self.timer.timeout.connect(self.tick); self.timer.start()

    def say(self, t): self.osd.setText(t); self.osd.adjustSize(); self.osd.show(); self.osd.raise_(); self.osdT.start()
    def act(self, menu, text, fn, key=None, checkable=False):
        a = QAction(text, self); a.setCheckable(checkable); a.triggered.connect(lambda _=False: fn())
        if key: a.setShortcut(QKeySequence(key))
        menu.addAction(a); self.addAction(a); return a
    def menus(self):
        mb = self.menuBar(); m = mb.addMenu("Media")
        self.act(m, "Open File…", self.open_files, "Ctrl+O"); self.act(m, "Open Folder…", self.open_folder, "Ctrl+F")
        self.act(m, "Open Network Share (\\\\server\\share, ftp)…", self.open_share, "Ctrl+Shift+O")
        self.act(m, "Open Network Stream / Livestream…", self.open_url, "Ctrl+N")
        self.act(m, "Open Playlist (M3U/PLS)…", self.open_playlist, "Ctrl+Shift+L"); self.act(m, "Save Playlist…", self.save_playlist)
        self.act(m, "Open Subtitle…", self.open_sub, "Ctrl+S")
        self.recentM = m.addMenu("Recent"); self.fill_recent(); m.addSeparator(); self.act(m, "Quit", self.close, "Ctrl+Q")
        p = mb.addMenu("Playback")
        self.act(p, "Play/Pause", self.toggle, "Space"); self.act(p, "Stop", self.stop, "S")
        self.act(p, "Next", self.next, "N"); self.act(p, "Previous", lambda: self.play_idx(self.idx-1), "P")
        self.act(p, "Jump +10s", lambda: self.jump(10000), "Right"); self.act(p, "Jump -10s", lambda: self.jump(-10000), "Left")
        self.act(p, "Jump +1min", lambda: self.jump(60000), "Ctrl+Right"); self.act(p, "Jump -1min", lambda: self.jump(-60000), "Ctrl+Left")
        self.act(p, "Frame step", self.frame_step, "E")
        self.act(p, "Loop A-B", self.loop_ab, "L"); self.act(p, "Repeat mode", self.cycle_repeat, "R")
        sp = p.addMenu("Speed")
        for r in (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0): self.act(sp, f"{r}x", lambda r=r: self.set_rate(r))
        self.act(sp, "Faster", lambda: self.set_rate(self.mp.playbackRate()*1.25), "+"); self.act(sp, "Slower", lambda: self.set_rate(self.mp.playbackRate()/1.25), "-")
        self.act(sp, "Normal", lambda: self.set_rate(1.0), "=")
        a = mb.addMenu("Audio")
        self.act(a, "Volume up", lambda: self.vol.setValue(self.vol.value()+5), "Up"); self.act(a, "Volume down", lambda: self.vol.setValue(self.vol.value()-5), "Down")
        self.act(a, "Mute", self.mute, "M")
        self.audM = a.addMenu("Audio Track"); self.audM.aboutToShow.connect(lambda: self.fill_tracks(self.audM, self.mp.audioTracks(), self.mp.activeAudioTrack(), self.mp.setActiveAudioTrack))
        v = mb.addMenu("Video")
        self.act(v, "Fullscreen", self.fullscreen, "F"); self.act(v, "Exit fullscreen", lambda: self.isFullScreen() and self.fullscreen(), "Esc")
        self.act(v, "Always on top", self.ontop, "Ctrl+T", True); self.act(v, "Snapshot", self.snap, "Shift+S")
        self.subM = v.addMenu("Subtitle Track"); self.subM.aboutToShow.connect(self.fill_subs)
        asp = v.addMenu("Aspect Ratio"); g = QActionGroup(self)
        for t, mode in (("Fit", Qt.KeepAspectRatio), ("Fill (crop)", Qt.KeepAspectRatioByExpanding), ("Stretch", Qt.IgnoreAspectRatio)):
            ac = self.act(asp, t, lambda mode=mode, t=t: (self.video.setAspectRatioMode(mode), self.say(t)), None, True); g.addAction(ac); ac.setChecked(t == "Fit")
        self.act(v, "Subtitle delay +100ms", lambda: self.sub_delay(100), "H"); self.act(v, "Subtitle delay -100ms", lambda: self.sub_delay(-100), "G")
        self.act(v, "Subtitles off/on", self.sub_toggle, "Shift+V")
        self.act(v, "Mini player", self.mini, "Ctrl+M")
        self.act(v, "Playlist", lambda: self.dock.setVisible(not self.dock.isVisible()), "Ctrl+L")
        self.act(v, "Library", lambda: self.libDock.setVisible(not self.libDock.isVisible()), "Ctrl+B")
        t = mb.addMenu("Tools"); self.act(t, "Settings…", self.settings, "Ctrl+,")
        if sys.platform == "win32": self.act(t, "Use Raphplay for video files…", self.make_default)
        h = mb.addMenu("Help")
        self.act(h, "Check for Updates…", self.manual_update)
        au = self.act(h, "Check automatically at start", self.toggle_auto, None, True); au.setChecked(self.cfg.value("autoupdate", "true") == "true")
        self.act(h, f"About (build {VERSION})", lambda: QMessageBox.information(self, "Raphplay", f"Raphplay build {VERSION}"))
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
        self.subLabel.move((self.video.width()-self.subLabel.width())//2, self.video.height()-self.subLabel.height()-36); self.subLabel.show(); self.subLabel.raise_()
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
        QApplication.instance().setStyleSheet(QSS.replace(BASE_ACCENT2, b).replace(BASE_ACCENT, a))
        self.icPlay, self.icPause = icon("play"), icon("pause")
    def settings(self):
        d = QDialog(self); d.setWindowTitle("Settings"); f = QFormLayout(d)
        th = QComboBox(); th.addItems(list(THEMES)); th.setCurrentText(self.cfg.value("theme", "Violet"))
        au = QCheckBox("Check for updates at start"); au.setChecked(self.cfg.value("autoupdate", "true") == "true")
        rs = QCheckBox("Resume where I stopped"); rs.setChecked(self.cfg.value("resume", "true") == "true")
        f.addRow("Accent colour", th); f.addRow(au); f.addRow(rs)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); f.addRow(bb)
        if d.exec():
            self.cfg.setValue("theme", th.currentText()); self.cfg.setValue("autoupdate", "true" if au.isChecked() else "false"); self.cfg.setValue("resume", "true" if rs.isChecked() else "false")
            self.apply_theme()
    def make_default(self):
        try: register_defaults(); self.say("Registered - choose Raphplay in the Windows window")
        except Exception as e: self.say(f"Failed: {e}")
    # ---- mini player
    def mini(self):
        self.mini_on = not self.mini_on; m = self.mini_on
        if m: self.normalGeo = self.geometry()
        self.menuBar().setVisible(not m); self.ctl.setVisible(not m); self.dock.hide(); self.libDock.hide()
        self.setWindowFlags((self.windowFlags() | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint) if m else (self.windowFlags() & ~Qt.FramelessWindowHint & ~Qt.WindowStaysOnTopHint))
        self.show()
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
    def toggle_auto(self): self.cfg.setValue("autoupdate", "false" if self.cfg.value("autoupdate", "true") == "true" else "true")
    def manual_update(self):
        if not getattr(sys, "frozen", False): return self.say("Updates work in the installed .exe only")
        self.silent = False; self.say("Checking for updates …"); self.upd.check()
    def update_msg(self, m):
        if not self.silent: self.say(m)
        self.silent = True
    def update_found(self, build, name, url):
        self.silent = True
        if QMessageBox.question(self, "Update available", f"{name} is available (you have build {VERSION}).\nInstall now? Raphplay restarts afterwards.") == QMessageBox.Yes:
            self.say("Downloading update …"); self.upd.download(url)
    def update_ready(self, path):
        self.save_pos(); apply_update(path); QApplication.quit()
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
    def mute(self): self.ao.setMuted(not self.ao.isMuted()); self.say("Mute" if self.ao.isMuted() else "Sound on")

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
        self.playlist.append(p); self.plw.addItem(title or title_of(p))
    def open_files(self):
        f, _ = QFileDialog.getOpenFileNames(self, "Open", self.cfg.value("dir", ""), "Media (*" + " *".join(EXTS) + ");;All (*.*)")
        if f: self.cfg.setValue("dir", os.path.dirname(f[0])); self.add(f)
    def open_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Folder", self.cfg.value("dir", ""))
        if d: self.cfg.setValue("dir", d); self.add([d])
    def open_url(self):
        u, ok = QInputDialog.getText(self, "Network Stream / Livestream", "URL (http, https, m3u8, rtsp, rtmp, udp …):")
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
        self.save_pos(); self.idx = i; p = self.playlist[i]; self.ab = [None, None]; self.bAB.setText("A-B")
        self.plw.setCurrentRow(i); self.mp.setSource(QUrl(p) if is_url(p) else QUrl.fromLocalFile(p)); self.mp.play()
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
        if self.ab[0] is None: self.ab[0] = t; self.bAB.setText("A-…"); self.say("Loop A set")
        elif self.ab[1] is None: self.ab[1] = t; self.bAB.setText("A-B ✓"); self.say("Loop A-B on")
        else: self.ab = [None, None]; self.bAB.setText("A-B"); self.say("Loop off")
    def cycle_repeat(self): self.repeat = (self.repeat+1) % 3; self.bRep.setText(["⟲ off", "⟲ all", "⟲ one"][self.repeat])
    def set_shuffle(self): self.shuffle = self.bShuf.isChecked(); self.say("Shuffle " + ("on" if self.shuffle else "off"))
    def ontop(self):
        self.setWindowFlag(Qt.WindowStaysOnTopHint, not bool(self.windowFlags() & Qt.WindowStaysOnTopHint)); self.show()
    def snap(self):
        img = self.mp.videoSink().videoFrame().toImage() if self.mp.videoSink() else None
        if img is None or img.isNull(): return self.say("No frame")
        d = os.path.join(os.path.expanduser("~"), "Pictures"); os.makedirs(d, exist_ok=True)
        img.save(os.path.join(d, f"raphplay_{fmt(self.mp.position()).replace(':','-')}.png")); self.say("Snapshot saved")
    def fullscreen(self):
        fs = not self.isFullScreen(); self.menuBar().setVisible(not fs); self.ctl.setVisible(not fs); self.dock.setVisible(False); self.libDock.setVisible(False)
        self.showFullScreen() if fs else (self.showNormal(), self.video.unsetCursor())
    def tick(self):
        pl = self.mp.playbackState() == QMediaPlayer.PlayingState
        self.bPlay.setIcon(self.icPause if pl else self.icPlay)
        n = self.mp.duration(); t = self.mp.position(); live = n <= 0 and self.mp.mediaStatus() in (QMediaPlayer.LoadedMedia, QMediaPlayer.BufferedMedia, QMediaPlayer.BufferingMedia) and self.idx >= 0
        self.live.setVisible(live); self.pos.setEnabled(not live)
        self.buf.setText("Buffering …" if self.mp.mediaStatus() in (QMediaPlayer.LoadingMedia, QMediaPlayer.StalledMedia, QMediaPlayer.BufferingMedia) else "")
        if not self.seeking and not live and n > 0: self.pos.setValue(int(t/n*1000))
        self.tl.setText(fmt(t)); self.tr.setText("LIVE" if live else fmt(n))
        self.show_sub(t)
        if self.ab[1] is not None and t >= self.ab[1]: self.mp.setPosition(self.ab[0])
        if self.isFullScreen():
            self.idle += 1
            if self.idle > 15: self.ctl.setVisible(False); self.video.setCursor(Qt.BlankCursor)
    def eventFilter(self, o, e):
        if e.type() == QEvent.MouseMove and self.isFullScreen():
            self.idle = 0; self.ctl.setVisible(True); self.video.unsetCursor()
        return super().eventFilter(o, e)
    def wheelEvent(self, e): self.vol.setValue(self.vol.value() + (5 if e.angleDelta().y() > 0 else -5))
    def mouseDoubleClickEvent(self, e): self.mini() if self.mini_on else self.fullscreen()
    def closeEvent(self, e): self.save_pos(); self.mp.stop(); super().closeEvent(e)
    def dragEnterEvent(self, e): e.acceptProposedAction()
    def dropEvent(self, e):
        fs = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        for f in fs:
            if f.lower().endswith(SUBS): self.load_sub_file(f)
        self.add([f for f in fs if not f.lower().endswith(SUBS)])

if __name__ == "__main__":
    app = QApplication(sys.argv); app.setStyleSheet(QSS)
    w = Player(); w.show()
    if len(sys.argv) > 1: w.add(sys.argv[1:])
    sys.exit(app.exec())
