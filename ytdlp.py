"""Resolve YouTube and other web-video pages into direct stream URLs using the yt-dlp engine.

The engine is not bundled: on Windows it is downloaded once from the official yt-dlp releases
and kept up to date, because video sites change often."""
import json, os, re, shutil, subprocess, sys, time, urllib.request

SITES = re.compile(r"^https?://([a-z0-9-]+\.)*(youtube\.com|youtu\.be|youtube-nocookie\.com|twitch\.tv|vimeo\.com|dailymotion\.com|"
                   r"tiktok\.com|twitter\.com|x\.com|facebook\.com|fb\.watch|reddit\.com|soundcloud\.com|bilibili\.com|arte\.tv|"
                   r"ardmediathek\.de|zdf\.de)(/|$)", re.I)
FLAGS = 0x08000000 if sys.platform == "win32" else 0   # no console window
EXE = "yt-dlp.exe" if sys.platform == "win32" else "yt-dlp"

def needs_engine(url): return bool(SITES.match(url))
def is_playlist(url): return "/playlist" in url.lower()

def find(data_dir):
    p = os.path.join(data_dir, EXE)
    return p if os.path.isfile(p) else shutil.which("yt-dlp")

def _run(exe, args, timeout=90):
    return subprocess.run([exe] + args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, creationflags=FLAGS)

def update(exe):
    try: _run(exe, ["-U"], 180)
    except Exception: pass

def ensure(data_dir, status=None):
    exe = find(data_dir)
    if exe:
        if exe.startswith(data_dir) and time.time() - os.path.getmtime(exe) > 7 * 86400:
            update(exe); os.utime(exe, None)       # refresh at most once a week
        return exe
    if sys.platform != "win32": raise RuntimeError("yt-dlp is not installed")
    os.makedirs(data_dir, exist_ok=True); dst = os.path.join(data_dir, EXE)
    if status: status("Downloading video engine …")
    req = urllib.request.Request("https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe", headers={"User-Agent": "Raphplay"})
    with urllib.request.urlopen(req, timeout=60) as r, open(dst + ".part", "wb") as f: shutil.copyfileobj(r, f)
    if os.path.getsize(dst + ".part") < 5_000_000: raise IOError("download incomplete")
    os.replace(dst + ".part", dst); return dst

def _fail(r):
    lines = [l for l in (r.stderr or "").strip().splitlines() if l.strip()]
    return RuntimeError(re.sub(r"^ERROR:\s*", "", lines[-1]) if lines else f"exit code {r.returncode}")

FMT = "best[height<=1080][vcodec^=avc1]/best[height<=1080]/best"
FMT_LOW = "best[height<=480][vcodec^=avc1]/best[height<=480]/worst"

def resolve(url, data_dir, status=None, fmt=FMT):
    exe = ensure(data_dir, status)
    args = ["-j", "--no-playlist", "--no-warnings", "-f", fmt, url]
    r = _run(exe, args)
    if r.returncode != 0: update(exe); r = _run(exe, args)       # site changed? update the engine once and retry
    if r.returncode != 0 or not r.stdout.strip(): raise _fail(r)
    d = json.loads(r.stdout.strip().splitlines()[0])
    return {"url": d["url"], "title": d.get("title") or url, "live": bool(d.get("is_live"))}

def expand(url, data_dir, status=None):
    """Playlist page -> [(video_url, title)]"""
    exe = ensure(data_dir, status)
    r = _run(exe, ["--flat-playlist", "-j", "--no-warnings", url], 120)
    if r.returncode != 0 and not r.stdout.strip(): raise _fail(r)
    out = []
    for line in r.stdout.splitlines():
        try: d = json.loads(line)
        except ValueError: continue
        u = d.get("url") or d.get("webpage_url")
        if u and not u.startswith("http") and d.get("id"): u = "https://www.youtube.com/watch?v=" + d["id"]
        if u: out.append((u, d.get("title") or u))
    return out
