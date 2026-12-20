"""Raphplay - media player."""
import sys, os, random, re, urllib.parse
from PySide6.QtCore import Qt, QTimer, QSettings, QEvent
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QSlider, QLabel, QFileDialog, QFrame, QStyle, QDockWidget, QListWidget, QInputDialog, QMenu)
import vlc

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
#ctl{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #1d1d26,stop:1 #14141a);border-top:1px solid #3a3a46} #ctl QWidget{background:transparent}
"""
PLS = (".m3u", ".m3u8", ".pls")
STREAMS = ("http://", "https://", "rtsp://", "rtmp://", "rtp://", "udp://", "mms://", "mmsh://", "srt://", "ftp://", "sftp://", "smb://", "nfs://", "dav://", "davs://", "ssh://")
CACHE = {"Low latency (0.3 s)": 300, "Normal (1.5 s)": 1500, "Stable (5 s)": 5000, "Very stable (10 s)": 10000}
EXTS = (".mp4",".mkv",".avi",".mov",".webm",".wmv",".flv",".m4v",".ts",".mp3",".flac",".wav",".ogg",".m4a",".aac",".opus")
EQ = ["Flat","Bass Boost","Treble Boost","Rock","Pop","Jazz","Classical","Live"]

def is_url(p): return p.lower().startswith(STREAMS)
def norm(p):
    """UNC paths (\\\\server\\share), smb:// and URLs are accepted as typed."""
    p = p.strip().strip('"')
    if p.startswith("file:///"): p = urllib.parse.unquote(p[8:])
    return p
def read_playlist(f):
    out = []; base = os.path.dirname(f)
    for line in open(f, encoding="utf-8", errors="ignore"):
        line = line.strip()
        if f.lower().endswith(".pls"):
            m = re.match(r"File\d+=(.+)", line, re.I)
            if m: line = m.group(1)
            else: continue
        elif not line or line.startswith("#"): continue
        out.append(line if is_url(line) or os.path.isabs(line) else os.path.join(base, line))
    return out
def title_of(p): return p if is_url(p) else (os.path.basename(p.rstrip("/\\")) or p)

def fmt(ms):
    s = max(ms, 0)//1000; h, r = divmod(s, 3600); m, s = divmod(r, 60)
    return f"{h}:{m:02}:{s:02}" if h else f"{m:02}:{s:02}"

class Player(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = QSettings("Raphplay", "Raphplay")
        self.setWindowTitle("Raphplay"); self.resize(1100, 680); self.setAcceptDrops(True)
        self.inst = vlc.Instance("--avcodec-hw=any", "--drop-late-frames", "--skip-frames", "--no-video-title-show", "--no-snapshot-preview", "--quiet"); self.mp = self.inst.media_player_new()
        self.playlist = []; self.idx = -1; self.seeking = False
        self.cache = int(self.cfg.value("cache", 1500)); self.rec = None
        self.ab = [None, None]; self.repeat = 0; self.shuffle = False; self.idle = 0
        self.video = QFrame(); self.video.setStyleSheet("background:#000"); self.video.setMouseTracking(True)
        if sys.platform == "win32": self.mp.set_hwnd(int(self.video.winId()))
        else: self.mp.set_xwindow(int(self.video.winId()))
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
        self.bSpd = QPushButton("1.0x"); self.bSpd.setToolTip("Speed"); self.bSpd.clicked.connect(lambda: self.rate_menu())
        self.pos = QSlider(Qt.Horizontal); self.pos.setRange(0, 1000)
        self.pos.sliderPressed.connect(lambda: setattr(self, "seeking", True)); self.pos.sliderReleased.connect(self.seek)
        self.tl = QLabel("00:00"); self.tr = QLabel("00:00")
        self.live = QLabel("● LIVE"); self.live.setStyleSheet("color:#ff4d5e;font-weight:600"); self.live.hide()
        self.buf = QLabel(""); self.buf.setStyleSheet("color:#8c88a8")
        self.vol = QSlider(Qt.Horizontal); self.vol.setRange(0, 200); self.vol.setFixedWidth(110)
        self.vol.valueChanged.connect(lambda v: (self.mp.audio_set_volume(v), self.volL.setText(f"{v}%"), self.cfg.setValue("vol", v)))
        self.volL = QLabel("100%"); self.volL.setFixedWidth(40)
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
        self.menus(); QApplication.instance().installEventFilter(self)
        self.timer = QTimer(self, interval=200); self.timer.timeout.connect(self.tick); self.timer.start()

    def say(self, t): self.osd.setText(t); self.osd.adjustSize(); self.osd.show(); self.osd.raise_(); self.osdT.start()
    def act(self, menu, text, fn, key=None, checkable=False):
        a = QAction(text, self); a.setCheckable(checkable)
        a.triggered.connect(lambda _=False: fn())
        if key: a.setShortcut(QKeySequence(key))
        menu.addAction(a); self.addAction(a); return a
    def menus(self):
        mb = self.menuBar(); m = mb.addMenu("Media")
        self.act(m, "Open File…", self.open_files, "Ctrl+O"); self.act(m, "Open Folder…", self.open_folder, "Ctrl+F")
        self.act(m, "Open Network Share (SMB/UNC/NFS/FTP)…", self.open_share, "Ctrl+Shift+O")
        self.act(m, "Open Network Stream / Livestream…", self.open_url, "Ctrl+N")
        self.act(m, "Open Playlist (M3U/PLS)…", self.open_playlist, "Ctrl+Shift+L"); self.act(m, "Save Playlist…", self.save_playlist)
        self.act(m, "Record Stream…", self.record, "Ctrl+R")
        cm = m.addMenu("Network Caching"); cg = QActionGroup(self)
        for t, v in CACHE.items():
            a = self.act(cm, t, lambda v=v: self.set_cache(v), None, True); a.setChecked(v == self.cache); cg.addAction(a); self.act(m, "Open Subtitle…", self.open_sub, "Ctrl+S")
        self.recentM = m.addMenu("Recent"); self.fill_recent(); m.addSeparator(); self.act(m, "Quit", self.close, "Ctrl+Q")
        p = mb.addMenu("Playback")
        self.act(p, "Play/Pause", self.toggle, "Space"); self.act(p, "Stop", self.stop, "S")
        self.act(p, "Next", self.next, "N"); self.act(p, "Previous", lambda: self.play_idx(self.idx-1), "P")
        self.act(p, "Jump +10s", lambda: self.jump(10000), "Right"); self.act(p, "Jump -10s", lambda: self.jump(-10000), "Left")
        self.act(p, "Jump +1min", lambda: self.jump(60000), "Ctrl+Right"); self.act(p, "Jump -1min", lambda: self.jump(-60000), "Ctrl+Left")
        self.act(p, "Frame step", lambda: self.mp.next_frame(), "E")
        self.act(p, "Loop A-B", self.loop_ab, "L"); self.act(p, "Repeat mode", self.cycle_repeat, "R")
        sp = p.addMenu("Speed")
        for r in (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0): self.act(sp, f"{r}x", lambda r=r: self.set_rate(r))
        self.act(sp, "Faster", lambda: self.set_rate(self.mp.get_rate()*1.25), "+"); self.act(sp, "Slower", lambda: self.set_rate(self.mp.get_rate()/1.25), "-")
        self.act(sp, "Normal", lambda: self.set_rate(1.0), "=")
        a = mb.addMenu("Audio")
        self.act(a, "Volume up", lambda: self.vol.setValue(self.vol.value()+5), "Up"); self.act(a, "Volume down", lambda: self.vol.setValue(self.vol.value()-5), "Down")
        self.act(a, "Mute", lambda: (self.mp.audio_toggle_mute(), self.say("Mute")), "M")
        self.audM = a.addMenu("Audio Track"); self.audM.aboutToShow.connect(lambda: self.fill_tracks(self.audM, self.mp.audio_get_track_description, self.mp.audio_get_track, self.mp.audio_set_track))
        self.act(a, "Audio delay +100ms", lambda: self.delay("audio", 100000), "K"); self.act(a, "Audio delay -100ms", lambda: self.delay("audio", -100000), "J")
        eq = a.addMenu("Equalizer"); self.act(eq, "Off", lambda: self.set_eq(None))
        for i, n in enumerate(EQ): self.act(eq, n, lambda i=i: self.set_eq(i))
        v = mb.addMenu("Video")
        self.act(v, "Fullscreen", self.fullscreen, "F"); self.act(v, "Exit fullscreen", lambda: self.isFullScreen() and self.fullscreen(), "Esc")
        self.act(v, "Always on top", self.ontop, "Ctrl+T", True); self.act(v, "Snapshot", self.snap, "Shift+S")
        self.subM = v.addMenu("Subtitle Track"); self.subM.aboutToShow.connect(lambda: self.fill_tracks(self.subM, self.mp.video_get_spu_description, self.mp.video_get_spu, self.mp.video_set_spu))
        self.act(v, "Subtitle delay +100ms", lambda: self.delay("sub", 100000), "H"); self.act(v, "Subtitle delay -100ms", lambda: self.delay("sub", -100000), "G")
        asp = v.addMenu("Aspect Ratio"); g = QActionGroup(self)
        for t, val in (("Default", None), ("16:9", "16:9"), ("4:3", "4:3"), ("21:9", "21:9"), ("1:1", "1:1")):
            ac = self.act(asp, t, lambda val=val, t=t: (self.mp.video_set_aspect_ratio(val), self.say(f"Aspect: {t}")), None, True); g.addAction(ac)
        self.act(v, "Playlist", lambda: self.dock.setVisible(not self.dock.isVisible()), "Ctrl+L")
    def fill_recent(self):
        self.recentM.clear()
        for p in self.cfg.value("recent", []) or []:
            self.act(self.recentM, os.path.basename(p) or p, lambda p=p: self.add([p]))
    def fill_tracks(self, menu, desc, cur, setter):
        menu.clear(); c = cur()
        for tid, name in desc() or []:
            a = self.act(menu, name.decode() if isinstance(name, bytes) else str(name), lambda tid=tid: setter(tid), None, True); a.setChecked(tid == c)
    def set_eq(self, i):
        if i is None: self.mp.set_equalizer(None); self.say("Equalizer off")
        else: self.mp.set_equalizer(vlc.AudioEqualizer.new_from_preset(i)); self.say(f"EQ: {EQ[i]}")
    def delay(self, kind, us):
        if kind == "audio": self.mp.audio_set_delay(self.mp.audio_get_delay()+us); self.say(f"Audio delay {self.mp.audio_get_delay()//1000} ms")
        else: self.mp.video_set_spu_delay(self.mp.video_get_spu_delay()+us); self.say(f"Sub delay {self.mp.video_get_spu_delay()//1000} ms")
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
        if p.lower().endswith(PLS) and (os.path.isfile(p) or p.lower().startswith(("http://", "https://"))):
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
        u, ok = QInputDialog.getText(self, "Network Stream / Livestream", "URL (http, https, m3u8, rtsp, rtmp, udp, srt …):")
        if ok and u.strip(): self.add([u])
    def open_share(self):
        u, ok = QInputDialog.getText(self, "Network Share", "\\\\server\\share  or  smb://user:pass@server/share/folder  (also nfs://, ftp://, sftp://):")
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
    def set_cache(self, v): self.cache = v; self.cfg.setValue("cache", v); self.say(f"Caching {v} ms")
    def record(self):
        if self.idx < 0: return
        f, _ = QFileDialog.getSaveFileName(self, "Record to", "recording.ts", "Transport Stream (*.ts);;MP4 (*.mp4)")
        if f: self.rec = f; self.play_idx(self.idx); self.say("Recording …")
    def open_sub(self):
        f, _ = QFileDialog.getOpenFileName(self, "Subtitle", "", "Subtitles (*.srt *.ass *.ssa *.sub *.vtt)")
        if f: self.mp.add_slave(vlc.MediaSlaveType.subtitle, "file:///" + f.replace("\\", "/").lstrip("/"), True); self.say("Subtitle loaded")
    def play_idx(self, i):
        if not 0 <= i < len(self.playlist): return
        self.save_pos(); self.idx = i; p = self.playlist[i]; self.ab = [None, None]; self.bAB.setText("A-B")
        self.plw.setCurrentRow(i); md = self.inst.media_new(p); md.add_option(f":network-caching={self.cache}"); md.add_option(":file-caching=300")
        if self.rec:
            mux = "mp4" if self.rec.lower().endswith(".mp4") else "ts"
            md.add_option(":sout=#duplicate{dst=display,dst=std{access=file,mux=" + mux + ",dst='" + self.rec.replace("\\", "/") + "'}}"); self.rec = None
        self.mp.set_media(md); self.mp.play()
        self.setWindowTitle(f"{self.plw.item(i).text()} - Raphplay"); self.live.setVisible(is_url(p) and not p.lower().endswith(EXTS))
        rec = [x for x in (self.cfg.value("recent", []) or []) if x != p]; self.cfg.setValue("recent", ([p] + rec)[:10]); self.fill_recent()
        last = self.cfg.value("pos/" + p)
        if last and float(last) > 5000: QTimer.singleShot(600, lambda: self.mp.set_time(int(float(last))))
    def save_pos(self):
        if 0 <= self.idx < len(self.playlist):
            t, n = self.mp.get_time(), self.mp.get_length(); k = "pos/" + self.playlist[self.idx]
            if t > 0 and n > 0 and t < n - 10000: self.cfg.setValue(k, t)
            else: self.cfg.remove(k)
    def next(self):
        if self.shuffle and len(self.playlist) > 1: self.play_idx(random.choice([i for i in range(len(self.playlist)) if i != self.idx]))
        else: self.play_idx(self.idx+1)
    def toggle(self):
        if self.idx < 0: return self.open_files()
        if self.mp.get_state() in (vlc.State.Ended, vlc.State.Stopped): self.play_idx(self.idx)
        else: self.mp.pause()
    def stop(self): self.save_pos(); self.mp.stop()
    def jump(self, ms): self.mp.set_time(max(0, self.mp.get_time()+ms)); self.say(("+" if ms > 0 else "") + f"{ms//1000}s")
    def set_rate(self, r): r = max(0.25, min(4.0, r)); self.mp.set_rate(r); self.bSpd.setText(f"{r:g}x"); self.say(f"Speed {r:g}x")
    def rate_menu(self):
        m = QMenu(self)
        for r in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0): m.addAction(f"{r}x", lambda r=r: self.set_rate(r))
        m.exec(self.bSpd.mapToGlobal(self.bSpd.rect().topLeft()))
    def seek(self): self.mp.set_position(self.pos.value()/1000); self.seeking = False
    def loop_ab(self):
        t = self.mp.get_time()
        if self.ab[0] is None: self.ab[0] = t; self.bAB.setText("A-…"); self.say("Loop A set")
        elif self.ab[1] is None: self.ab[1] = t; self.bAB.setText("A-B ✓"); self.say("Loop A-B on")
        else: self.ab = [None, None]; self.bAB.setText("A-B"); self.say("Loop off")
    def cycle_repeat(self):
        self.repeat = (self.repeat+1) % 3; self.bRep.setText(["⟲ off", "⟲ all", "⟲ one"][self.repeat])
    def set_shuffle(self): self.shuffle = self.bShuf.isChecked(); self.say("Shuffle " + ("on" if self.shuffle else "off"))
    def ontop(self):
        self.setWindowFlag(Qt.WindowStaysOnTopHint, not bool(self.windowFlags() & Qt.WindowStaysOnTopHint)); self.show()
    def snap(self):
        d = os.path.join(os.path.expanduser("~"), "Pictures"); os.makedirs(d, exist_ok=True)
        self.mp.video_take_snapshot(0, os.path.join(d, f"raphplay_{fmt(self.mp.get_time()).replace(':','-')}.png"), 0, 0); self.say("Snapshot saved")
    def fullscreen(self):
        fs = not self.isFullScreen(); self.menuBar().setVisible(not fs); self.ctl.setVisible(not fs); self.dock.setVisible(False)
        self.showFullScreen() if fs else (self.showNormal(), self.video.unsetCursor())
    def tick(self):
        pl = self.mp.is_playing()
        self.bPlay.setIcon(self.style().standardIcon(QStyle.SP_MediaPause if pl else QStyle.SP_MediaPlay))
        n = self.mp.get_length(); live = n <= 0 and self.mp.get_state() in (vlc.State.Playing, vlc.State.Buffering, vlc.State.Opening)
        self.live.setVisible(live); self.pos.setEnabled(not live)
        st = self.mp.get_state(); self.buf.setText("Buffering …" if st in (vlc.State.Buffering, vlc.State.Opening) else "")
        if not self.seeking and not live: self.pos.setValue(int(max(self.mp.get_position(), 0)*1000))
        t = self.mp.get_time(); self.tl.setText(fmt(t)); self.tr.setText("LIVE" if live else fmt(n))
        if self.ab[1] is not None and t >= self.ab[1]: self.mp.set_time(self.ab[0])
        if self.isFullScreen():
            self.idle += 1
            if self.idle > 15: self.ctl.setVisible(False); self.video.setCursor(Qt.BlankCursor)
        if self.mp.get_state() in (vlc.State.Ended, vlc.State.Error) and self.idx >= 0:
            if self.mp.get_state() == vlc.State.Error and not is_url(self.playlist[self.idx]): self.say("Cannot play file")
            if self.repeat == 2: self.play_idx(self.idx)
            elif self.idx+1 < len(self.playlist) or self.shuffle: self.next()
            elif self.repeat == 1: self.play_idx(0)
    def eventFilter(self, o, e):
        if e.type() == QEvent.MouseMove and self.isFullScreen():
            self.idle = 0; self.ctl.setVisible(True); self.video.unsetCursor()
        if e.type() == QEvent.Wheel and o is self.video.windowHandle(): pass
        return super().eventFilter(o, e)
    def wheelEvent(self, e): self.vol.setValue(self.vol.value() + (5 if e.angleDelta().y() > 0 else -5))
    def mouseDoubleClickEvent(self, e): self.fullscreen()
    def closeEvent(self, e): self.save_pos(); self.mp.stop(); super().closeEvent(e)
    def dragEnterEvent(self, e): e.acceptProposedAction()
    def dropEvent(self, e):
        fs = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        subs = [f for f in fs if f.lower().endswith((".srt", ".ass", ".ssa", ".vtt"))]
        for s in subs: self.mp.add_slave(vlc.MediaSlaveType.subtitle, "file:///" + s.replace("\\", "/").lstrip("/"), True)
        self.add([f for f in fs if f not in subs])

if __name__ == "__main__":
    app = QApplication(sys.argv); app.setStyleSheet(QSS)
    w = Player(); w.show()
    if len(sys.argv) > 1: w.add(sys.argv[1:])
    sys.exit(app.exec())
