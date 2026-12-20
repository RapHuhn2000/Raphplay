"""Raphplay - media player."""
import sys, os, random, re, json, subprocess, tempfile, threading, urllib.parse, urllib.request
from PySide6.QtCore import Qt, QTimer, QSettings, QEvent, QUrl, QObject, Signal
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QSlider, QLabel, QFileDialog, QStyle, QDockWidget, QListWidget, QInputDialog, QMenu, QMessageBox)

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
    out = []; base = os.path.dirname(f)
    for line in open(f, encoding="utf-8", errors="ignore"):
        line = line.strip()
        if f.lower().endswith(".pls"):
            m = re.match(r"File\d+=(.+)", line, re.I)
            if not m: continue
            line = m.group(1)
        elif not line or line.startswith("#"): continue
        out.append(line if is_url(line) or os.path.isabs(line) else os.path.join(base, line))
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
        def btn(icon, tip, fn, checkable=False):
            b = QPushButton(); b.setIcon(st.standardIcon(icon)); b.setToolTip(tip); b.setCheckable(checkable); b.clicked.connect(fn); return b
        self.bPlay = btn(QStyle.SP_MediaPlay, "Play/Pause (Space)", self.toggle)
        bStop = btn(QStyle.SP_MediaStop, "Stop (S)", self.stop)
        bPrev = btn(QStyle.SP_MediaSkipBackward, "Previous (P)", lambda: self.play_idx(self.idx-1))
        bNext = btn(QStyle.SP_MediaSkipForward, "Next (N)", self.next)
        bFs = btn(QStyle.SP_TitleBarMaxButton, "Fullscreen (F)", self.fullscreen)
        self.bShuf = btn(QStyle.SP_BrowserReload, "Shuffle", self.set_shuffle, True)
        self.bRep = QPushButton("⟲ off"); self.bRep.setToolTip("Repeat (R)"); self.bRep.clicked.connect(self.cycle_repeat)
        self.bAB = QPushButton("A-B"); self.bAB.setToolTip("Loop A-B (L)"); self.bAB.clicked.connect(self.loop_ab)
        self.bSpd = QPushButton("1x"); self.bSpd.setToolTip("Speed"); self.bSpd.clicked.connect(self.rate_menu)
        self.pos = QSlider(Qt.Horizontal); self.pos.setRange(0, 1000)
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
        row.addStretch(); row.addWidget(self.buf); [row.addWidget(w) for w in (bFs, self.vol, self.volL)]; cl.addLayout(row)
        c = QWidget(); l = QVBoxLayout(c); l.setContentsMargins(0, 0, 0, 0); l.setSpacing(0)
        l.addWidget(self.video, 1); l.addWidget(self.ctl); self.setCentralWidget(c)
        self.plw = QListWidget(); self.plw.itemDoubleClicked.connect(lambda i: self.play_idx(self.plw.row(i)))
        self.dock = QDockWidget("Playlist", self); self.dock.setWidget(self.plw)
        self.addDockWidget(Qt.RightDockWidgetArea, self.dock); self.dock.hide()
        self.osd = QLabel("", self.video); self.osd.setStyleSheet("background:rgba(16,16,20,200);color:#fff;padding:6px 12px;border-radius:8px;font-size:16px")
        self.osd.move(16, 16); self.osd.hide(); self.osdT = QTimer(self, singleShot=True, interval=1500, timeout=self.osd.hide)
        self.vol.setValue(int(self.cfg.value("vol", 100)))
        self.mp.mediaStatusChanged.connect(self.status_changed); self.mp.errorOccurred.connect(lambda e, m: self.say("Error: " + m))
        self.upd = Updater(self); self.silent = True
        self.upd.found.connect(self.update_found); self.upd.none.connect(self.update_msg)
        self.upd.failed.connect(self.update_msg); self.upd.done.connect(self.update_ready)
        self.menus(); QApplication.instance().installEventFilter(self)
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
        self.act(v, "Playlist", lambda: self.dock.setVisible(not self.dock.isVisible()), "Ctrl+L")
        h = mb.addMenu("Help")
        self.act(h, "Check for Updates…", self.manual_update)
        au = self.act(h, "Check automatically at start", self.toggle_auto, None, True); au.setChecked(self.cfg.value("autoupdate", "true") == "true")
        self.act(h, f"About (build {VERSION})", lambda: QMessageBox.information(self, "Raphplay", f"Raphplay build {VERSION}"))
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
    def _add1(self, p):
        p = norm(p)
        if p.lower().endswith(PLS) and (os.path.isfile(p)):
            try:
                for q in read_playlist(p): self._add1(q)
                return
            except OSError: pass
        self.playlist.append(p); self.plw.addItem(title_of(p))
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
        self.setWindowTitle(f"{self.plw.item(i).text()} - Raphplay")
        rec = [x for x in (self.cfg.value("recent", []) or []) if x != p]; self.cfg.setValue("recent", ([p] + rec)[:10]); self.fill_recent()
        last = self.cfg.value("pos/" + p)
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
        fs = not self.isFullScreen(); self.menuBar().setVisible(not fs); self.ctl.setVisible(not fs); self.dock.setVisible(False)
        self.showFullScreen() if fs else (self.showNormal(), self.video.unsetCursor())
    def tick(self):
        pl = self.mp.playbackState() == QMediaPlayer.PlayingState
        self.bPlay.setIcon(self.style().standardIcon(QStyle.SP_MediaPause if pl else QStyle.SP_MediaPlay))
        n = self.mp.duration(); t = self.mp.position(); live = n <= 0 and self.mp.mediaStatus() in (QMediaPlayer.LoadedMedia, QMediaPlayer.BufferedMedia, QMediaPlayer.BufferingMedia) and self.idx >= 0
        self.live.setVisible(live); self.pos.setEnabled(not live)
        self.buf.setText("Buffering …" if self.mp.mediaStatus() in (QMediaPlayer.LoadingMedia, QMediaPlayer.StalledMedia, QMediaPlayer.BufferingMedia) else "")
        if not self.seeking and not live and n > 0: self.pos.setValue(int(t/n*1000))
        self.tl.setText(fmt(t)); self.tr.setText("LIVE" if live else fmt(n))
        if self.ab[1] is not None and t >= self.ab[1]: self.mp.setPosition(self.ab[0])
        if self.isFullScreen():
            self.idle += 1
            if self.idle > 15: self.ctl.setVisible(False); self.video.setCursor(Qt.BlankCursor)
    def eventFilter(self, o, e):
        if e.type() == QEvent.MouseMove and self.isFullScreen():
            self.idle = 0; self.ctl.setVisible(True); self.video.unsetCursor()
        return super().eventFilter(o, e)
    def wheelEvent(self, e): self.vol.setValue(self.vol.value() + (5 if e.angleDelta().y() > 0 else -5))
    def mouseDoubleClickEvent(self, e): self.fullscreen()
    def closeEvent(self, e): self.save_pos(); self.mp.stop(); super().closeEvent(e)
    def dragEnterEvent(self, e): e.acceptProposedAction()
    def dropEvent(self, e): self.add([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])

if __name__ == "__main__":
    app = QApplication(sys.argv); app.setStyleSheet(QSS)
    w = Player(); w.show()
    if len(sys.argv) > 1: w.add(sys.argv[1:])
    sys.exit(app.exec())
