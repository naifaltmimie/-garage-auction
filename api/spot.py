"""Where does tonight's plate hang on this photo?

  GET /api/spot?u=h:userfiles30/….jpg    22 characters (src/app/regplate/spot.ts reads them), or nothing where the finder is not sure
  GET /api/spot                          wakes the finder up: the lobby asks for this, so the first car does not wait

Only the photos of the game are looked at (spot/photos.txt), in their light copy, the one every phone shows. Nothing of a photo is kept: the answer stays at
the edge and on the phone that asked, for good, because a photo never changes under its name."""
import hashlib, io, os, sys, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, quote, urlparse

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'spot')
sys.path.insert(0, HERE)
YEAR = 31536000
UA = 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36'
_lock, _find, _ours = threading.Lock(), None, None


def finder():
    """the finder with its model, opened once for all the photos this machine will see"""
    global _find
    if _find is None:
        import find
        import onnxruntime as ort
        o = ort.SessionOptions()
        o.intra_op_num_threads = o.inter_op_num_threads = 1  # one processor is all there is
        o.log_severity_level = 3
        find._net = ort.InferenceSession(os.path.join(HERE, 'plates.onnx'), o, providers=['CPUExecutionProvider'])
        _find = find
    return _find


def ours():
    """the start of a photo's sha1 -> where its car stands"""
    global _ours
    if _ours is None:
        with open(os.path.join(HERE, 'photos.txt'), encoding='ascii') as f:
            _ours = {x[:10]: [int(x[k:k + 2]) / 100 for k in (10, 12, 14, 16)] if x[10:11] != '-' else None for x in f.read().split()}
    return _ours


def light(u):
    """the light copy. Haraj makes it when somebody first asks for it, which can take a few seconds"""
    r = urllib.request.Request(f'https://postcdn.haraj.com.sa/{quote(u[2:])}-700.webp', headers={'User-Agent': UA, 'Accept': 'image/webp,image/*,*/*;q=0.8'})
    for turn in range(2):
        try:
            with urllib.request.urlopen(r, timeout=9) as a:
                return a.read(6_000_000)
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                return None
            if turn:
                raise
        except OSError:
            if turn:
                raise
        time.sleep(.25)


class handler(BaseHTTPRequestHandler):
    def say(self, status, text, keep):
        body = text.encode()
        self.send_response(status)
        self.send_header('content-type', 'text/plain; charset=utf-8')
        self.send_header('content-length', str(len(body)))
        if keep:
            self.send_header('cache-control', f'public, max-age={keep}' + (', immutable' if keep == YEAR else ''))
            self.send_header('vercel-cdn-cache-control', f'public, max-age={keep}')
        else:
            self.send_header('cache-control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = parse_qs(urlparse(self.path).query).get('u', [''])[0]
        if not u:
            with _lock:
                finder()
            return self.say(200, 'awake', 0)
        known, name = ours(), hashlib.sha1(u.encode()).hexdigest()[:10]
        if name not in known:
            return self.say(404, 'not one of ours', 3600)
        try:
            photo = light(u)
        except Exception as e:  # a hiccup on the way: nothing is remembered, the phone may ask again
            print('photo', type(e).__name__, e)
            return self.say(502, 'photo out of reach', 0)
        if not photo:
            return self.say(200, '', 86400)
        try:
            with _lock:
                f = finder()
                code = f.look(f.open_(io.BytesIO(photo)), known[name]).get('code', '')
        except Exception as e:
            print('finder', type(e).__name__, e)
            code = ''
        self.say(200, code, YEAR)

    def log_message(self, *_):
        pass
