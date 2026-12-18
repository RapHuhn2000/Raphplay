"""Raphplay - media player."""
import sys, os
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QSlider, QLabel, QFileDialog, QFrame, QStyle, QDockWidget, QListWidget, QInputDialog)
import vlc

QSS = """
QMainWindow,QWidget{background:#24242c;color:#e8e8ee;font-family:'Segoe UI';font-size:13px;}
QMenuBar{background:#101014;} QMenuBar::item{padding:6px 10px;border-radius:8px} QMenuBar::item:selected{background:#33333d}
QMenu{background:#1b1b22;border:1px solid #3a3a46;padding:4px} QMenu::item{padding:6px 24px;border-radius:6px}
QMenu::item:selected{background:#33333d}
QPushButton{background:transparent;border:none;min-width:20px;min-height:20px;padding:6px;border-radius:8px}
QPushButton:hover{background:#33333d} QPushButton:pressed{background:#7c5cff}
QSlider::groove:horizontal{height:4px;background:#3a3a46;border-radius:2px}
QSlider::sub-page:horizontal{background:#7c5cff;border-radius:2px}
QSlider::handle:horizontal{background:#7c5cff;width:12px;margin:-5px 0;border-radius:6px}
QDockWidget{color:#e8e8ee} QDockWidget::title{background:#101014;padding:6px}
QListWidget{background:#15151a;border:none} QListWidget::item{padding:6px;border-radius:6px}
QListWidget::item:selected{background:#7c5cff;color:#fff}
QToolTip{background:#1b1b22;color:#e8e8ee;border:1px solid #3a3a46}
"""
def fmt(ms):
    s = max(ms, 0)//1000; h, r = divmod(s, 3600); m, s = divmod(r, 60)
    return f"{h}:{m:02}:{s:02}" if h else f"{m:02}:{s:02}"

class Player(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MyPlayer"); self.resize(1000, 640); self.setAcceptDrops(True)
        self.inst = vlc.Instance(); self.mp = self.inst.media_player_new()
        self.playlist = []; self.idx = -1; self.seeking = False
        self.video = QFrame(); self.video.setStyleSheet("background:#000")
        if sys.platform == "win32": self.mp.set_hwnd(int(self.video.winId()))
        else: self.mp.set_xwindow(int(self.video.winId()))
        st = self.style()
        def btn(icon, tip, fn):
            b = QPushButton(); b.setIcon(st.standardIcon(icon)); b.setToolTip(tip); b.clicked.connect(fn); return b
        self.bPlay = btn(QStyle.SP_MediaPlay, "Play/Pause (Space)", self.toggle)
        bStop = btn(QStyle.SP_MediaStop, "Stop", self.stop)
        bPrev = btn(QStyle.SP_MediaSkipBackward, "Prev", lambda: self.play_idx(self.idx-1))
        bNext = btn(QStyle.SP_MediaSkipForward, "Next", lambda: self.play_idx(self.idx+1))
        bFs = btn(QStyle.SP_TitleBarMaxButton, "Fullscreen (F)", self.fullscreen)
        self.pos = QSlider(Qt.Horizontal); self.pos.setRange(0, 1000)
        self.pos.sliderPressed.connect(lambda: setattr(self, "seeking", True))
        self.pos.sliderReleased.connect(self.seek)
        self.tl = QLabel("00:00"); self.tr = QLabel("00:00")
        self.vol = QSlider(Qt.Horizontal); self.vol.setRange(0, 200); self.vol.setValue(100); self.vol.setFixedWidth(110)
        self.vol.valueChanged.connect(lambda v: self.mp.audio_set_volume(v))
        self.volL = QLabel("100%"); self.vol.valueChanged.connect(lambda v: self.volL.setText(f"{v}%"))
        seekRow = QHBoxLayout(); [seekRow.addWidget(w) for w in (self.tl, self.pos, self.tr)]
        self.ctl = QWidget(); cl = QVBoxLayout(self.ctl); cl.setContentsMargins(8, 4, 8, 6); cl.addLayout(seekRow)
        row = QHBoxLayout(); [row.addWidget(w) for w in (self.bPlay, bStop, bPrev, bNext)]
        row.addStretch(); [row.addWidget(w) for w in (bFs, self.vol, self.volL)]; cl.addLayout(row)
        c = QWidget(); l = QVBoxLayout(c); l.setContentsMargins(0, 0, 0, 0); l.setSpacing(0)
        l.addWidget(self.video, 1); l.addWidget(self.ctl); self.setCentralWidget(c)
        self.plw = QListWidget(); self.plw.itemDoubleClicked.connect(lambda i: self.play_idx(self.plw.row(i)))
        self.dock = QDockWidget("Playlist", self); self.dock.setWidget(self.plw)
        self.addDockWidget(Qt.RightDockWidgetArea, self.dock); self.dock.hide()
        self.menus(); self.timer = QTimer(self, interval=200); self.timer.timeout.connect(self.tick); self.timer.start()

    def act(self, menu, text, fn, key=None):
        a = QAction(text, self); a.triggered.connect(lambda _=False: fn())
        if key: a.setShortcut(QKeySequence(key))
        menu.addAction(a); self.addAction(a)
    def menus(self):
        m = self.menuBar().addMenu("Media")
        self.act(m, "Open File…", self.open_files, "Ctrl+O"); self.act(m, "Open Network Stream…", self.open_url, "Ctrl+N")
        self.act(m, "Quit", self.close, "Ctrl+Q")
        p = self.menuBar().addMenu("Playback")
        self.act(p, "Play/Pause", self.toggle, "Space"); self.act(p, "Stop", self.stop, "S")
        self.act(p, "Jump +10s", lambda: self.jump(10000), "Right"); self.act(p, "Jump -10s", lambda: self.jump(-10000), "Left")
        self.act(p, "Faster", lambda: self.rate(1.25), "+"); self.act(p, "Slower", lambda: self.rate(0.8), "-")
        self.act(p, "Normal speed", lambda: self.mp.set_rate(1.0), "=")
        a = self.menuBar().addMenu("Audio")
        self.act(a, "Volume up", lambda: self.vol.setValue(self.vol.value()+5), "Up")
        self.act(a, "Volume down", lambda: self.vol.setValue(self.vol.value()-5), "Down")
        self.act(a, "Mute", lambda: self.mp.audio_toggle_mute(), "M")
        self.act(a, "Next audio track", self.next_audio)
        v = self.menuBar().addMenu("Video")
        self.act(v, "Fullscreen", self.fullscreen, "F"); self.act(v, "Next subtitle", self.next_sub, "V")
        self.act(v, "Playlist", lambda: self.dock.setVisible(not self.dock.isVisible()), "Ctrl+L")
        self.act(v, "Exit fullscreen", lambda: self.isFullScreen() and self.fullscreen(), "Esc")
    def add(self, paths):
        for p in paths: self.playlist.append(p); self.plw.addItem(os.path.basename(p) if os.path.exists(p) else p)
        if self.idx < 0 and self.playlist: self.play_idx(0)
    def open_files(self):
        f, _ = QFileDialog.getOpenFileNames(self, "Open", "", "Media (*.mp4 *.mkv *.avi *.mov *.webm *.mp3 *.flac *.wav *.ogg *.m4a);;All (*.*)")
        if f: self.add(f)
    def open_url(self):
        u, ok = QInputDialog.getText(self, "Network Stream", "URL:")
        if ok and u: self.add([u])
    def play_idx(self, i):
        if not 0 <= i < len(self.playlist): return
        self.idx = i; self.plw.setCurrentRow(i); self.mp.set_media(self.inst.media_new(self.playlist[i])); self.mp.play()
        self.setWindowTitle(f"{self.plw.item(i).text()} - MyPlayer")
    def toggle(self):
        if self.mp.get_state() in (vlc.State.Ended, vlc.State.Stopped) or self.idx < 0:
            self.play_idx(max(self.idx, 0))
        else: self.mp.pause()
    def stop(self): self.mp.stop()
    def jump(self, ms): self.mp.set_time(max(0, self.mp.get_time()+ms))
    def rate(self, f): self.mp.set_rate(self.mp.get_rate()*f)
    def seek(self): self.mp.set_position(self.pos.value()/1000); self.seeking = False
    def fullscreen(self):
        fs = not self.isFullScreen()
        self.menuBar().setVisible(not fs); self.ctl.setVisible(not fs)
        self.showFullScreen() if fs else self.showNormal()
    def _cycle(self, get_desc, get_cur, set_cur):
        t = get_desc()
        if t:
            ids = [x[0] for x in t]; cur = get_cur()
            set_cur(ids[(ids.index(cur)+1) % len(ids)] if cur in ids else ids[0])
    def next_audio(self): self._cycle(self.mp.audio_get_track_description, self.mp.audio_get_track, self.mp.audio_set_track)
    def next_sub(self): self._cycle(self.mp.video_get_spu_description, self.mp.video_get_spu, self.mp.video_set_spu)
    def tick(self):
        self.bPlay.setIcon(self.style().standardIcon(QStyle.SP_MediaPause if self.mp.is_playing() else QStyle.SP_MediaPlay))
        if not self.seeking: self.pos.setValue(int(max(self.mp.get_position(), 0)*1000))
        self.tl.setText(fmt(self.mp.get_time())); self.tr.setText(fmt(self.mp.get_length()))
        if self.mp.get_state() == vlc.State.Ended: self.play_idx(self.idx+1)
    def mouseDoubleClickEvent(self, e): self.fullscreen()
    def dragEnterEvent(self, e): e.acceptProposedAction()
    def dropEvent(self, e): self.add([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])

if __name__ == "__main__":
    app = QApplication(sys.argv); app.setStyleSheet(QSS)
    w = Player(); w.show()
    if len(sys.argv) > 1: w.add(sys.argv[1:])
    sys.exit(app.exec())
