"""Cast local files and streams to DLNA / UPnP-AV renderers (many smart TVs, receivers, Kodi, ...)."""
import http.server, mimetypes, os, re, socket, socketserver, threading, time, itertools
import urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

SSDP = ("239.255.255.250", 1900)
ST = "urn:schemas-upnp-org:device:MediaRenderer:1"

def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(("8.8.8.8", 80)); return s.getsockname()[0]    # no packet is sent
    except OSError: return "127.0.0.1"
    finally: s.close()

def describe(loc):
    xml = urllib.request.urlopen(loc, timeout=3).read().decode("utf-8", "ignore")
    root = ET.fromstring(re.sub(r'\sxmlns(:\w+)?="[^"]+"', "", xml))
    name = (root.findtext(".//device/friendlyName") or "TV").strip()
    for svc in root.iter("service"):
        stype = (svc.findtext("serviceType") or "").strip()
        if "AVTransport" in stype:
            return {"name": name, "type": stype, "control": urllib.parse.urljoin(loc, svc.findtext("controlURL").strip())}
    return None

def discover(timeout=3.0):
    msg = ('M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\nMX: 2\r\nST: %s\r\n\r\n' % ST).encode()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP); s.settimeout(0.4)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
    locs = set()
    try:
        for _ in range(2): s.sendto(msg, SSDP)
        end = time.time() + timeout
        while time.time() < end:
            try: data, _ = s.recvfrom(65507)
            except socket.timeout: continue
            m = re.search(rb"(?im)^location:\s*(\S+)", data)
            if m: locs.add(m.group(1).decode())
    except OSError: pass
    finally: s.close()
    out = []
    for loc in locs:
        try:
            d = describe(loc)
            if d and all(d["control"] != o["control"] for o in out): out.append(d)
        except Exception: pass
    return sorted(out, key=lambda d: d["name"].lower())

def soap(dev, action, args):
    inner = "".join(f"<{k}>{v}</{k}>" for k, v in args)
    body = ('<?xml version="1.0" encoding="utf-8"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body><u:%s xmlns:u="%s">%s</u:%s></s:Body></s:Envelope>'
            % (action, dev["type"], inner, action))
    req = urllib.request.Request(dev["control"], body.encode("utf-8"),
        {"Content-Type": 'text/xml; charset="utf-8"', "SOAPACTION": '"%s#%s"' % (dev["type"], action)})
    return urllib.request.urlopen(req, timeout=8).read().decode("utf-8", "ignore")

class _Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def do_HEAD(self): self._serve(False)
    def do_GET(self): self._serve(True)
    def _serve(self, body):
        path = self.server.files.get(urllib.parse.unquote(self.path.split("?")[0].lstrip("/")))
        if not path or not os.path.isfile(path): self.send_error(404); return
        size = os.path.getsize(path); start, end, code = 0, size - 1, 200
        m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if m and (m.group(1) or m.group(2)):
            code = 206
            if m.group(1): start = int(m.group(1)); end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
            else: start = max(0, size - int(m.group(2)))
            if start > end or start >= size: self.send_response(416); self.send_header("Content-Range", f"bytes */{size}"); self.send_header("Content-Length", "0"); self.end_headers(); return
        self.send_response(code)
        self.send_header("Content-Type", mimetypes.guess_type(path)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(end - start + 1)); self.send_header("Accept-Ranges", "bytes")
        self.send_header("transferMode.dlna.org", "Streaming")
        self.send_header("contentFeatures.dlna.org", "DLNA.ORG_OP=01;DLNA.ORG_CI=0;DLNA.ORG_FLAGS=01700000000000000000000000000000")
        if code == 206: self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        if not body: return
        try:
            with open(path, "rb") as f:
                f.seek(start); left = end - start + 1
                while left > 0:
                    chunk = f.read(min(256 * 1024, left))
                    if not chunk: break
                    self.wfile.write(chunk); left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): pass

class _Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True

class Cast:
    def __init__(self): self.dev = None; self.srv = None; self.ip = local_ip(); self.n = itertools.count(1)
    @property
    def active(self): return self.dev is not None
    def _serve(self, path):
        if self.srv is None:
            self.srv = _Server(("0.0.0.0", 0), _Handler); self.srv.files = {}
            threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        name = f"m{next(self.n)}{os.path.splitext(path)[1].lower()}"; self.srv.files[name] = path
        return f"http://{self.ip}:{self.srv.server_address[1]}/{name}"
    def start(self, dev, media, title, is_url=False):
        url = media if is_url else self._serve(media)
        mime = mimetypes.guess_type(url.split("?")[0])[0] or "video/mp4"
        kind = "audioItem.musicTrack" if mime.startswith("audio") else "videoItem"
        didl = ('<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" xmlns:dc="http://purl.org/dc/elements/1.1/" '
                'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/"><item id="0" parentID="-1" restricted="1"><dc:title>%s</dc:title>'
                '<upnp:class>object.item.%s</upnp:class><res protocolInfo="http-get:*:%s:*">%s</res></item></DIDL-Lite>' % (escape(title), kind, mime, escape(url)))
        soap(dev, "SetAVTransportURI", [("InstanceID", "0"), ("CurrentURI", escape(url)), ("CurrentURIMetaData", escape(didl))])
        soap(dev, "Play", [("InstanceID", "0"), ("Speed", "1")]); self.dev = dev; self.paused = False
    def toggle(self):
        if not self.dev: return
        self.paused = not self.paused
        soap(self.dev, "Pause" if self.paused else "Play", [("InstanceID", "0")] + ([] if self.paused else [("Speed", "1")]))
    def seek(self, ms):
        if self.dev:
            s = ms // 1000; soap(self.dev, "Seek", [("InstanceID", "0"), ("Unit", "REL_TIME"), ("Target", f"{s//3600:02}:{s%3600//60:02}:{s%60:02}")])
    def stop(self):
        d, self.dev = self.dev, None
        if d:
            try: soap(d, "Stop", [("InstanceID", "0")])
            except Exception: pass
