#!/usr/bin/env python3
"""Where is the number plate on a photograph of a car, and what does light do to it there? Runs on this computer only, for photos that a phone has asked for anyway.

  python3 -I scripts/plates/find.py --serve            one line in: {"u", "file", "car"?}, one line out: {"u", "code"}. scripts/try/plates.mjs talks to it
  python3 -I scripts/plates/find.py FILE.webp …        the same, with everything it thought

A detector (open-image-models, MIT) says roughly where; four lines are laid along the edges of the metal, to a quarter of a pixel; the white, the black and the
sharpness of the photo are read there. Wherever one of these is in doubt the answer is empty and the photo stays as it is: a wrong plate is worse than none.
The code is what src/app/regplate/spot.ts reads (22 characters). Nothing of a photo is kept here."""
import json, os, sys
import numpy as np, onnxruntime as ort
from PIL import Image

HERE = os.path.dirname(os.path.realpath(__file__))
MODEL = next((p for p in (os.path.join(d, '.tools/models/plate/yolo-v9-s-608.onnx') for d in (os.getcwd(), os.path.join(HERE, '../..'))) if os.path.exists(p)), None)
WIDE = {'us': 202., 'eu': 473.}
LUMA = np.array([.299, .587, .114], np.float32)

# ---------------------------------------------------------------- roughly where
_net = None
def net():
    global _net
    if _net is None:
        o = ort.SessionOptions(); o.intra_op_num_threads = 4; o.log_severity_level = 3
        _net = ort.InferenceSession(MODEL, o)
    return _net
def boxes(im, least=.12):
    """[x1, y1, x2, y2, sure] in the picture's own pixels, the surest first"""
    s = net(); n = s.get_inputs()[0].shape[2]; w, h = im.size; k = min(n / w, n / h); W, H = round(w * k), round(h * k); x0, y0 = (n - W) // 2, (n - H) // 2
    a = np.full((n, n, 3), 114, np.uint8); a[y0:y0 + H, x0:x0 + W] = np.asarray(im.resize((W, H), Image.BILINEAR))
    r = s.run(None, {s.get_inputs()[0].name: (a.transpose(2, 0, 1)[None] / 255).astype(np.float32)})[0]
    return sorted([[(b[1] - x0) / k, (b[2] - y0) / k, (b[3] - x0) / k, (b[4] - y0) / k, float(b[6])] for b in r if b[6] >= least], key=lambda b: -b[4])
def share(a, b):
    """how much two boxes have in common, 0 to 1"""
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0: return 0.
    return w * h / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - w * h)

# ---------------------------------------------------------------- reading between the pixels
def at(im, x, y):
    """the picture at any place, between its pixels too: pixel (0, 0) has its middle at (.5, .5)"""
    h, w = im.shape[:2]; x = np.clip(x - .5, 0, w - 1.001); y = np.clip(y - .5, 0, h - 1.001); i, j = x.astype(np.int32), y.astype(np.int32)
    f, g = (x - i).astype(np.float32), (y - j).astype(np.float32)
    if im.ndim == 3: f, g = f[..., None], g[..., None]
    return (im[j, i] * (1 - f) + im[j, i + 1] * f) * (1 - g) + (im[j + 1, i] * (1 - f) + im[j + 1, i + 1] * f) * g
def smooth(a, s):
    r = max(1, int(np.ceil(s * 2.6))); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k = (k / k.sum()).astype(np.float32)
    for ax in (0, 1):
        p = [(0, 0)] * a.ndim; p[ax] = (r, r); b = np.pad(a, p, mode='edge'); a = sum(v * np.take(b, range(i, i + a.shape[ax]), axis=ax) for i, v in enumerate(k))
    return a
def meet(p, q):
    """two lines (a point and a direction each) meet here"""
    (x, y), (dx, dy) = p; (u, v), (ex, ey) = q; k = dx * ey - dy * ex
    if abs(k) < 1e-6: return None
    t = ((u - x) * ey - (v - y) * ex) / k; return np.array([x + t * dx, y + t * dy])
def homography(quad, W, H):
    A, b = [], []
    for (u, v), (x, y) in zip([(0, 0), (W, 0), (W, H), (0, H)], quad): A += [[u, v, 1, 0, 0, 0, -u * x, -v * x], [0, 0, 0, u, v, 1, -u * y, -v * y]]; b += [x, y]
    return np.append(np.linalg.solve(np.array(A, float), np.array(b, float)), 1).reshape(3, 3)
def flat(im, quad, W, H, k=1.):
    """what is inside the four corners, seen straight from the front: W x H units, k samples a unit"""
    M = homography(quad, W, H); u, v = np.meshgrid((np.arange(int(W * k)) + .5) / k, (np.arange(int(H * k)) + .5) / k); d = M[2, 0] * u + M[2, 1] * v + 1
    return at(im, (M[0, 0] * u + M[0, 1] * v + M[0, 2]) / d, (M[1, 0] * u + M[1, 1] * v + M[1, 2]) / d)

# ---------------------------------------------------------------- the four edges
ROOM = 170.  # the plate is looked at this large
def edges(P):
    g = smooth(P, 1.); gy, gx = np.zeros_like(g), np.zeros_like(g); gy[1:-1] = (g[2:] - g[:-2]) / 2; gx[:, 1:-1] = (g[:, 2:] - g[:, :-2]) / 2
    ay, ax = np.abs(gy).max(2), np.abs(gx).max(2)
    return np.clip(ay - .45 * ax, 0, None), np.clip(ax - .45 * ay, 0, None)
def lines(E, lo, hi, first, last, slopes, n=15):
    """the best straight edges that cross from `lo` to `hi`: y = a + b * (x - middle), with a between `first` and `last`. E is as wide as x"""
    xs = np.linspace(lo, hi, 44); mid = (lo + hi) / 2; a = np.arange(first, last, 1.); Y = a[:, None, None] + slopes[None, :, None] * (xs - mid)[None, None]
    h, w = E.shape; ok = (Y > 1) & (Y < h - 1); v = at(E, np.broadcast_to(xs, Y.shape), Y) * ok; s = (v / (v + E_HALF)).mean(2); out = []; t = s.copy(); half = (hi - lo) / 2
    for _ in range(n):
        i, j = np.unravel_index(t.argmax(), t.shape)
        if t[i, j] < .15: break
        out.append((a[i], slopes[j], s[i, j]))
        # the same edge once more, a little higher or a little more aslant: not another one
        t[((a - a[i]) / 2.6)[:, None] ** 2 + ((slopes - slopes[j]) * half / 9)[None] ** 2 < 1] = 0
    return out, mid
E_HALF = 7.
def quad_of(P, box, wide_only=None):
    """P: the neighbourhood, enlarged; box: where the detector saw the plate in it. All plausible frames, best first: [(score, corners, four supports)]"""
    Eh, Ev = edges(P); x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    H, hm = lines(Eh, x0 + .14 * w, x1 - .14 * w, y0 - .16 * h, y1 + .16 * h, np.linspace(-.62, .62, 63)); V, vm = lines(Ev.T, y0 + .2 * h, y1 - .2 * h, x0 - .14 * w, x1 + .14 * w, np.linspace(-.7, .7, 57))
    if len(H) < 2 or len(V) < 2: return []
    T, B = np.array([(i, j) for i in range(len(H)) for j in range(len(H)) if H[j][0] - H[i][0] > .42 * h and abs(H[j][1] - H[i][1]) < .22]).reshape(-1, 2).T
    L, R = np.array([(i, j) for i in range(len(V)) for j in range(len(V)) if V[j][0] - V[i][0] > .55 * w and abs(V[j][1] - V[i][1]) < .3]).reshape(-1, 2).T
    if not len(T) or not len(L): return []
    h_, v_ = np.array(H), np.array(V); tb = np.repeat(np.arange(len(T)), len(L)); lr = np.tile(np.arange(len(L)), len(T))
    def cross(hi, vi):  # y = a + b (x - hm), x = c + d (y - vm)
        a, b, c, d = h_[hi, 0], h_[hi, 1], v_[vi, 0], v_[vi, 1]; y = (a + b * (c - d * vm - hm)) / (1 - b * d); return np.stack([c + d * (y - vm), y], 1)
    q = np.stack([cross(T[tb], L[lr]), cross(T[tb], R[lr]), cross(B[tb], R[lr]), cross(B[tb], L[lr])], 1)  # n x 4 x 2
    # how much of each side really is an edge
    t = np.linspace(.07, .93, 26)[None, :, None]; sup = []
    for i, E in ((0, Eh), (1, Ev), (2, Eh), (3, Ev)):
        a, b = q[:, i][:, None], q[:, (i + 1) % 4][:, None]; p = a + (b - a) * t; v = at(E, p[..., 0], p[..., 1]); s = v / (v + E_HALF); sup.append(.6 * s.mean(1) + .4 * np.sort(s, 1)[:, :9].mean(1))
    sup = np.stack(sup, 1); bb = np.concatenate([q.min(1), q.max(1)], 1); iw = np.minimum(bb[:, 2], x1) - np.maximum(bb[:, 0], x0); ih = np.minimum(bb[:, 3], y1) - np.maximum(bb[:, 1], y0)
    I = np.clip(iw, 0, None) * np.clip(ih, 0, None); iou = I / ((bb[:, 2] - bb[:, 0]) * (bb[:, 3] - bb[:, 1]) + w * h - I)
    side = np.linalg.norm(np.roll(q, -1, 1) - q, axis=2); r1, r2 = side[:, 0] / side[:, 2], side[:, 1] / side[:, 3]; par = np.exp(-(np.log(r1) / .16) ** 2 - (np.log(r2) / .28) ** 2)
    score = np.exp(np.log(sup.clip(.02)).mean(1)) * (.55 + .45 * sup.min(1)) * iou ** 1.6 * (.5 + .5 * par); order = np.argsort(-score)[:6]
    return [(float(score[i]), q[i], sup[i], float(iou[i])) for i in order]

def sharpen(P, quad, rounds=3):
    """Every side again, point by point: where exactly does the metal end? Returns the corners, the share of points that agree on each side, and how far they scatter."""
    G = smooth(P, .6); q = quad.astype(float).copy(); agree, scatter, step = [0] * 4, [9.] * 4, [0.] * 4
    for turn in range(rounds):
        c = q.mean(0); fits = []
        for i in range(4):
            a, b = q[i], q[(i + 1) % 4]; d = (b - a) / np.linalg.norm(b - a); n = np.array([d[1], -d[0]]); n = n if (n @ ((a + b) / 2 - c)) > 0 else -n  # outward
            t = np.linspace(.07, .93, 72); reach = 6. if turn == 0 else 4.; o = np.arange(-reach, reach + .01, .25); base = a + (b - a) * t[:, None]
            pts = base[:, None] + n * o[None, :, None]; prof = at(G, pts[..., 0], pts[..., 1]); g = np.abs(np.diff(prof, axis=1)).sum(2) * 4 / 3  # colour levels a pixel
            m = (o[1:] + o[:-1]) / 2; near = np.exp(-(m / (reach * .8)) ** 2); top = (g * near).max(1)
            peak = (g[:, 1:-1] >= g[:, :-2]) & (g[:, 1:-1] >= g[:, 2:]) & (g[:, 1:-1] * near[1:-1] > .5 * top[:, None]) & (g[:, 1:-1] > 3.5)
            has = peak.any(1); k = g.shape[1] - 2 - np.argmax(peak[:, ::-1], 1)  # the outermost strong one
            k = np.clip(k, 1, g.shape[1] - 2); l0, l1, l2 = (g[np.arange(len(k)), k + z] for z in (-1, 0, 1)); den = l0 - 2 * l1 + l2; e = m[k] + np.where(np.abs(den) > 1e-6, .5 * (l0 - l2) / np.where(den == 0, 1, den), 0) * .25
            x = t * np.linalg.norm(b - a); w = has.astype(float)
            if w.sum() < 12: fits.append((a, d)); agree[i], scatter[i], step[i] = 0., 9., 0.; continue
            # the offset as a straight line along the side, those that lie far off count for nothing
            best = (0, 0., 0.)
            for u, v in [(u, v) for u in range(3, 70, 6) for v in range(u + 14, 72, 6)]:
                if not (w[u] and w[v]): continue
                s = (e[v] - e[u]) / (x[v] - x[u]); r = np.abs(e - e[u] - s * (x - x[u])); z = ((r < .7) * w).sum()
                if z > best[0]: best = (z, s, e[u] - s * x[u])
            s, z = best[1], best[2]
            for _ in range(4):
                r = e - s * x - z; ww = w * np.exp(-(r / .8) ** 2); A = np.stack([x, np.ones_like(x)], 1) * ww[:, None] ** .5; s, z = np.linalg.lstsq(A, e * ww ** .5, rcond=None)[0]
            r = e - s * x - z; good = (np.abs(r) < .9) & has; agree[i] = float(good.mean()); scatter[i] = float(np.sqrt((r[good] ** 2).mean())) if good.any() else 9.; step[i] = float(np.median(top[has]))
            p0 = a + n * z; p1 = a + d * x[-1] + n * (z + s * x[-1]); fits.append((p0, (p1 - p0) / np.linalg.norm(p1 - p0)))
        new = [meet(fits[(i - 1) % 4], fits[i]) for i in range(4)]
        if any(p is None for p in new): return q, agree, scatter, step
        new = np.array(new)
        if np.abs(new - q).max() > ROOM * .3: return q, [0] * 4, scatter, step
        q = new
    return q, agree, scatter, step

def seek(rgb, box):
    """The frame around the metal nearest to a box, in the photo's own pixels."""
    x0, y0, x1, y1 = box[:4]; w, h = x1 - x0, y1 - y0; k = ROOM / max(w, 1.6 * h); mx, my = .3 * w + 4, .45 * h + 4; H, W = rgb.shape[:2]
    X0, Y0, X1, Y1 = max(0, int(x0 - mx)), max(0, int(y0 - my)), min(W, int(x1 + mx)), min(H, int(y1 + my))
    c = Image.fromarray(rgb[Y0:Y1, X0:X1]); P = np.asarray(c.resize((max(8, round(c.width * k)), max(8, round(c.height * k))), Image.BICUBIC), np.float32); kx, ky = P.shape[1] / c.width, P.shape[0] / c.height
    b = [(x0 - X0) * kx, (y0 - Y0) * ky, (x1 - X0) * kx, (y1 - Y0) * ky]; out = []
    for score, q, sup, iou in quad_of(P, b)[:3]:
        q2, agree, scatter, step = sharpen(P, q); out.append({'score': score, 'sup': sup.round(2).tolist(), 'iou': iou, 'agree': [round(a, 2) for a in agree], 'scatter': [round(s / k, 2) for s in scatter], 'step': [round(s, 1) for s in step],
            'quad': q2 / [kx, ky] + [X0, Y0], 'rough': q / [kx, ky] + [X0, Y0]})
    return out

# ---------------------------------------------------------------- how it hangs
_poses = None
def poses():
    global _poses
    if _poses is None:
        yaw, tilt, roll = np.meshgrid(np.radians(np.arange(-76, 77, 4.)), np.radians(np.arange(-16, 41, 4.)), np.radians(np.arange(-12, 13, 3.)), indexing='ij'); _poses = np.stack([yaw.ravel(), tilt.ravel(), roll.ravel()], 1)
    return _poses
def seen_as(p, W, H, near):
    """a W x H sheet, turned about its upright by yaw, looked down on by tilt, the camera leaning by roll; `near`: its width over its distance. Four corners each, about its middle"""
    y, t, r = p[:, 0], p[:, 1], p[:, 2]; U = np.array([-W, W, W, -W]) / (2 * W); V = np.array([-H, -H, H, H]) / (2 * W)
    x, z = np.cos(y)[:, None] * U, np.sin(y)[:, None] * U; v = np.cos(t)[:, None] * V + np.sin(t)[:, None] * z * -1; d = 1 + near * (np.cos(t)[:, None] * z + np.sin(t)[:, None] * V); X, Y = x / d, v / d
    c, s = np.cos(r)[:, None], np.sin(r)[:, None]; return np.stack([c * X - s * Y, s * X + c * Y], 2)
def pose(quad, W, H, long_side):
    """How a real plate of this format would have to hang to be seen like this: (how far off its corners are at best, as a share of its width; yaw, tilt, roll in degrees; how odd that is)"""
    q = np.asarray(quad, float); q0 = q - q.mean(0); size = np.linalg.norm(q0); best = None
    for f in (.75, 1.1, 1.9):
        P = poses(); wide = np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3]); near = np.minimum(.6, wide / 2 / np.maximum(.3, np.cos(P[:, 0])) / (f * long_side))[:, None]; step = np.radians([2., 2., 1.5])
        for turn in range(4):
            S = seen_as(P, W, H, near); S = S - S.mean(1, keepdims=True); k = (S * q0[None]).sum((1, 2)) / (S ** 2).sum((1, 2)); off = np.sqrt((((S * k[:, None, None] - q0[None]) ** 2).sum(2)).mean(1)) / size * 2
            odd = (off / .022) ** 2 + (np.degrees(P[:, 2]) / 5) ** 2 + ((np.degrees(P[:, 1]) - 6) / 14) ** 2 + (np.degrees(P[:, 0]) / 55) ** 2 + (k < 0) * 1e3; i = int(odd.argmin())
            if best is None or odd[i] < best[-1]: best = (float(off[i]), *[float(v) for v in np.degrees(P[i])], float(odd[i]))
            g = np.stack(np.meshgrid([-1, 0, 1], [-1, 0, 1], [-1, 0, 1], indexing='ij'), -1).reshape(-1, 3); P = P[i] + g * step; near = np.full((len(P), 1), near[i, 0] if len(near) > 1 else near[0, 0]); step = step / 2
    return best

# ---------------------------------------------------------------- the plate's own lines, where they can still be seen
# A usual plate has a frame, a line between its two rows and two uprights; the long one the same, with the emblem's field between the uprights; the long one with the large emblem only
# the upright before its strip. These lines are laid over the photo by least squares: eight numbers for how the plate hangs, up to three for where its lines are, four for the light.
KIND = {'us': (202., (106.3, 178.1, 50.)), 'eu': (473., (219.3, 283.7, 50.)), 'logo': (473., (440.,))}
EDGE, GAP, H = 3., 1.1, 100.  # where the white begins inside the frame; how wide a line is; a plate is 100 high
def erf(x):
    t = 1 / (1 + .3275911 * np.abs(x)); return np.sign(x) * (1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - .284496736) * t + .254829592) * t * np.exp(-x * x))
def step(d, s): return .5 * (1 + erf(d / (1.4142 * s)))
def bar(d, w, s): return step(d + w / 2, s) - step(d - w / 2, s)
def drawn(kind, u, v, x, su, sv):
    """1 where the plate is white, 0 on its lines and outside, as blurred as it is seen"""
    W = KIND[kind][0]; t = step(u - EDGE, su) * step(W - EDGE - u, su) * step(v - EDGE, sv) * step(H - EDGE - v, sv) * (1 - bar(u - x[0], GAP, su))
    if kind == 'us': t = t * (1 - bar(u - x[1], GAP, su)) * (1 - bar(v - x[2], GAP, sv) * step(x[1] - u, su))
    if kind == 'eu': t = t * (1 - bar(u - x[1], GAP, su)) * (1 - bar(v - x[2], GAP, sv) * (1 - step(u - x[0], su) * step(x[1] - u, su)))
    return t
def places(kind, x, near, n):
    """points close to the lines and away from what is printed"""
    W = KIND[kind][0]; u, v = np.meshgrid(np.arange(EDGE - .8, W - EDGE + .81, n * (1 if W < 300 else 1.7)), np.arange(EDGE - .8, H - EDGE + .81, n)); u, v = u.ravel(), v.ravel(); dx, dy = np.minimum(u - EDGE, W - EDGE - u), np.minimum(v - EDGE, H - EDGE - v)
    ok = (np.minimum(dx, dy) < near) | (np.abs(u - x[0]) < near)
    if kind == 'us': ok |= (np.abs(u - x[1]) < near * .87) | ((np.abs(v - x[2]) < near) & (u < x[1]))
    if kind == 'eu': ok |= (np.abs(u - x[1]) < near) | ((np.abs(v - x[2]) < near) & ((u < x[0]) | (u > x[1])))
    ok &= ~((dx < 9) & (dy < 9)); return u[ok], v[ok]
def sample(im, M, u, v): d = M[2, 0] * u + M[2, 1] * v + M[2, 2]; return at(im, (M[0, 0] * u + M[0, 1] * v + M[0, 2]) / d, (M[1, 0] * u + M[1, 1] * v + M[1, 2]) / d)
def nudge(p, W):
    """a small turn, shift or lean about the plate's middle; each number moves a corner by about a unit"""
    a, b, c, d, e, f, g, h = p; k = 202 / W; T = np.array([[1, 0, -W / 2], [0, 1, -H / 2], [0, 0, 1.]]); return np.linalg.inv(T) @ np.array([[1 + a * k / 100, b / 50, c], [d * k / 100, 1 + e / 50, f], [g * k * k / 1e4, h / 5e3, 1.]]) @ T
def units(M, W):
    """how many units of the plate one pixel of the photo is, along the plate and up it"""
    c = lambda u, v: (lambda q: q[:2] / q[2])(M @ np.array([u, v, 1.])); m = c(W / 2, H / 2); return 1 / max(1e-3, np.linalg.norm(c(W / 2 + 1, H / 2) - m)), 1 / max(1e-3, np.linalg.norm(c(W / 2, H / 2 + 1) - m))
GRAIN = .5  # a pixel of a sharp photo is itself a blur of about this many pixels
def widths(M, W, s, grain=GRAIN): pu, pv = units(M, W); return (s * s + (grain * pu) ** 2) ** .5, (s * s + (grain * pv) ** 2) ** .5
def like(I, T, w=None):
    w = np.ones_like(I) if w is None else w; w = w / w.sum(); i, t = I - (w * I).sum(), T - (w * T).sum(); return float((w * i * t).sum() / max(1e-6, ((w * i * i).sum() * (w * t * t).sum()) ** .5))
def lay(g, blurred, M, kind, x, rounds, free=True, lv=None):
    """rounds: how blurred both are compared, in units, one after the other. `blurred(px)`: the photo, that much softer"""
    W = KIND[kind][0]; x = np.array(x, float); nx = len(x)
    for s in rounds:
        pu, pv = units(M, W); near = min(5., max(3., .9 * max(pu, pv))); u, v = places(kind, x, near, max(1.4, .55 * min(pu, pv))); soft = s / max(pu, pv); G = blurred(soft) if s > 1 else g; su, sv = widths(M, W, s)
        I = sample(G, M, u, v); T = drawn(kind, u, v, x, su, sv); U, V = (u - W / 2) / (W / 2), (v - 50) / 50
        if lv is None: lv = np.array([np.percentile(I, 80), 0, 0, np.percentile(I, 3)])
        J = []
        for i in range(8): p = np.zeros(8); p[i] = .3; J.append((sample(G, M @ nudge(p, W), u, v) - sample(G, M @ nudge(-p, W), u, v)) / .6)
        white = lv[0] + lv[1] * U + lv[2] * V
        if free:
            for i in range(nx): e = np.zeros(nx); e[i] = .3; J.append(-(drawn(kind, u, v, x + e, su, sv) - drawn(kind, u, v, x - e, su, sv)) / .6 * (white - lv[3]))
        J += [-T, -T * U, -T * V, T - 1]; r = I - (lv[3] + (white - lv[3]) * T); J = np.stack(J, 1); c = 1.5 * np.median(np.abs(r)) + 3; w = 1 / (1 + (r / c) ** 2); A = J.T @ (J * w[:, None]); d = np.arange(len(A)); A[d, d] = A[d, d] * 1.003 + 1e-6
        if free: k = 8 + np.arange(nx); A[k, k] += .02 * A[2, 2]; b = J.T @ (w * r); b[k] += .02 * A[2, 2] * (x - np.array(KIND[kind][1]))
        else: b = J.T @ (w * r)
        z = -np.linalg.solve(A, b); M = M @ nudge(z[:8].clip(-3, 3), W); M = M / M[2, 2]
        if free: x += z[8:8 + nx].clip(-1.5, 1.5)
        lv = lv + z[-4:]
    return M, x, lv, like(I, T, w), like(I, T)
def corners(M, W): return np.array([(lambda q: q[:2] / q[2])(M @ np.array([u, v, 1.])) for u, v in ((0, 0), (W, 0), (W, H), (0, H))])
def starts(q, kind, inner=False):
    """the frame as it was seen, and with a side a little further in or out; and a usual plate whose dark strip was taken for the car. `inner`: the plate lies further inside than that"""
    q = np.asarray(q, float); up, right = (q[0] - q[3] + q[1] - q[2]) / 2, (q[1] - q[0] + q[2] - q[3]) / 2
    for r in () if inner else (0, .13) if kind == 'us' else (0,):
        for t in (0, .07, -.07):
            for b in (0, .07, -.07): z = q.copy(); z[:2] += up * t; z[2:] -= up * b; z[1:3] += right * r; yield z
    if inner:
        for t in (0, -.11):
            for b in (0, -.11):
                for l, r in ((-.1, 0), (0, -.1), (-.1, -.1)): z = q.copy(); z[:2] += up * t; z[2:] -= up * b; z[1:3] += right * r; z[[0, 3]] -= right * l; yield z
def there(g, M, kind, x, gaudy=None):
    """How much of each inner line is really there: dark in its middle, light beside it. A share of its length for each, 0 to 1; for the large emblem: whether something stands in the middle and nothing beside it"""
    W = KIND[kind][0]; pu, pv = units(M, W)
    def look(us, vs, du, dv, unit, one_side=False):
        off = max(2.8, 1.6 * unit); m = np.min([sample(g, M, us + du * k, vs + dv * k) for k in (-.5, 0, .5)], 0); l, r = sample(g, M, us - du * off, vs - dv * off), sample(g, M, us + du * off, vs + dv * off)
        side = l if one_side else np.minimum(l, r); m = np.minimum(m, r) if one_side else m; deep = (side - m) / np.maximum(12, side); need = .5 * GAP / (GAP + 1.6 * unit); return float((deep > max(.035, need * .55)).mean())
    v = np.linspace(8, 92, 40); f = lambda c: np.full(40, c)
    if kind == 'us': return [look(f(x[0]), v, 1, 0, pu), look(np.linspace(8, x[1] - 5, 40), f(x[2]), 0, 1, pv), look(f(x[1]), v, 1, 0, pu, True)]
    if kind == 'eu': return [look(np.concatenate([np.linspace(8, x[0] - 5, 24), np.linspace(x[1] + 5, W - 8, 16)]), f(x[2]), 0, 1, pv), look(f(x[0]), v, 1, 0, pu), look(f(x[1]), v, 1, 0, pu)]
    def ink(u0, u1, all_=False):
        u, w = np.meshgrid(np.linspace(u0, u1, 24), np.linspace(12, 88, 24)); u, w = u.ravel(), w.ravel(); i = sample(g, M, u, w); return i if gaudy is None or all_ else np.where(sample(gaudy, M, u, w) > .5, 255., i)  # a red scribble beside the emblem is not print
    m, l, r = ink(205, 262, True), ink(140, 184), ink(282, 322); white = np.percentile(np.concatenate([l, r]), 60); dark = lambda i: float((i < .72 * white).mean())
    return [look(f(x[0]), v, 1, 0, pu), float(np.clip((dark(m) - .5 * (dark(l) + dark(r))) / .12, 0, 1)), float(np.clip(1 - max(dark(l), dark(r)) / .15, 0, 1))]
def bent(g, M, kind, x):
    """A plate that somebody bent, or that was pressed around a bumper, has the line between its rows a little higher or lower"""
    if kind == 'logo': return x
    n = 1 if kind == 'us' else 0; at_ = lambda d: there(g, M, kind, [x[0], x[1], x[2] + d])[n]
    if at_(0) > .5: return x
    k, d = max((at_(d), -abs(d), d) for d in range(-10, 11))[::2]; return np.array([x[0], x[1], x[2] + d]) if k > .6 else x
def framed(g, M, kind):
    """And does the plate end where it should? White just inside each side, and darker where its frame is or behind it: a share of each side"""
    W = KIND[kind][0]; pu, pv = units(M, W); t = np.linspace(.06, .94, 30); f = lambda c: np.full(30, c); out = []
    for i in range(4):
        unit = pv if i % 2 == 0 else pu; at_ = lambda d: sample(g, M, *((t * W, f(d)), (f(W - d), t * H), (t * W, f(H - d)), (f(d), t * H))[i]); inner = np.maximum(at_(6.), at_(7.5)); edge = np.min([at_(d) for d in (-.6 * unit, .8, 2.2)], 0); out.append((inner, edge))
    white = np.percentile(np.concatenate([o[0] for o in out]), 65); return [float(((i > .66 * white) & (e < .9 * i)).mean()) for i, e in out]
def evened(g, reach):
    """The same picture with its shadows taken off: every place against the lightest thing near it, so half a plate in the sun and half in the shade read alike"""
    r = max(1, int(round(reach))); m = g
    for ax in (0, 1):
        p = [(0, 0), (0, 0)]; p[ax] = (r, r); m = np.lib.stride_tricks.sliding_window_view(np.pad(m, p, mode='edge'), 2 * r + 1, axis=ax).max(-1)
    return 200 * g / np.maximum(25, smooth(m, max(.6, r * .5)))
def printed(rgb, quads, kinds, inner=False):
    """The plate's lines found on the photo, from these starts and among these kinds: [{kind, M, x, good, seen, quad}], the likeliest first"""
    all_ = np.concatenate(quads); m = .3 * np.ptp(all_[:, 0]) + 6; X, Y = max(0, int(all_[:, 0].min() - m)), max(0, int(all_[:, 1].min() - m)); c = rgb[Y:int(all_[:, 1].max() + m) + 1, X:int(all_[:, 0].max() + m) + 1]; g = c.astype(np.float32) @ LUMA; gaudy = ((c.max(2).astype(int) - c.min(2)) > 110).astype(np.float32)
    high = np.median([np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1]) for q in quads]) / 2; g = evened(g, high * .1); kept = {}
    def blurred(px): k = round(px / .15); return kept.setdefault(k, smooth(g, k * .15)) if k > 1 else g
    P = []
    for q, ks in zip(quads, kinds):
        for kind in ks:
            W, x = KIND[kind]
            for z in starts(q - [X, Y], kind, inner):
                try: M = homography(z, W, H)
                except np.linalg.LinAlgError: continue
                u, v = places(kind, x, 4., 3.); su, sv = widths(M, W, 2.4); P.append((like(sample(blurred(2.4 / max(units(M, W))), M, u, v), drawn(kind, u, v, x, su, sv)), kind, M))
    P.sort(key=lambda p: -p[0]); out = []
    for kind in dict.fromkeys(p[1] for p in P):
        had = []
        for _, k, M in [p for p in P if p[1] == kind][:9]:
            c = corners(M, KIND[kind][0])
            if any(np.abs(c - h).max() < .035 * np.ptp(c[:, 0]) for h in had): continue  # from here it ends in the same place
            if len(had) == 4: break
            had.append(c)
            try: r = lay(g, blurred, M, k, KIND[k][1], (2.4, 1.6, 1.1)); r = lay(g, blurred, r[0], kind, bent(g, r[0], kind, r[1]), (1., .9, .9), lv=r[2]); seen, frame = there(g, r[0], kind, r[1], gaudy), framed(g, r[0], kind)
            except Exception: continue
            if not np.isfinite(r[3]): continue
            out.append({'kind': kind, 'M': np.array([[1, 0, X], [0, 1, Y], [0, 0, 1.]]) @ r[0], 'x': r[1], 'light': r[2], 'good': r[3], 'plain': r[4], 'seen': [round(z, 2) for z in seen], 'frame': [round(z, 2) for z in frame], 'quad': corners(r[0], KIND[kind][0]) + [X, Y]})
            if min(seen) > .8 and min(frame) > .8 and r[3] > .85: break
    out.sort(key=lambda r: -worth(r))
    if not inner and (not out or worth(out[0]) < .4) and any('us' in k for k in kinds): out = sorted(out + printed(rgb, quads, [('us',) if 'us' in k else () for k in kinds], True), key=lambda r: -worth(r))
    return out
def worth(r):
    """how sure it is that these lines are a plate's"""
    a, b, c = r['seen'] if r['kind'] == 'logo' else sorted(r['seen'], reverse=True); return (.4 * a + .4 * b + .2 * c) * (.4 + .6 * min(a, b)) * (.5 + .5 * max(0, r['good'])) * min(1, .25 + 1.1 * min(r['frame']))

# ---------------------------------------------------------------- inside and outside
def rim(rgb, quad, W):
    """Just inside a plate's edge all is of one colour, and it is not the colour just outside: the share of each side for which that is so"""
    M = homography(quad, W, H); im = rgb.astype(np.float32); t = np.linspace(.06, .94, 28); line = lambda d: np.stack([sample(im, M, u, v) for u, v in ((t * W, np.full(28, d)), (np.full(28, W - d), t * H), (t * W, np.full(28, H - d)), (np.full(28, d), t * H))])
    outer = np.median(line(-6.), 1); best = None
    for d in (6., 11.):  # some have a second frame of their own
        i = line(d); own = np.median(i.reshape(-1, 3), 0); r = [float((np.linalg.norm(i[k] - own, axis=1) < np.linalg.norm(i[k] - outer[k], axis=1)).mean()) for k in range(4)]
        if best is None or min(r) > min(best[0]): best = r, own
    return best

# ---------------------------------------------------------------- the judge
def turned(b, car, w):
    """How far the car is turned, from where its plate is in it: in the middle, and we stand before it; near its end, and we see its flank. Degrees, or None where the photo cuts the car"""
    if not car: return None
    x = ((b[0] + b[2]) / 2 / w - car[0]) / max(.01, car[2]); near = min(x, 1 - x)
    if not .02 < near <= .5 or (x < .5 and car[0] + car[2] > .985) or (x > .5 and car[0] < .015): return None
    return float(np.degrees(np.arctan(.72 * max(0., .5 / near - 1) ** .58)) * np.sign(x - .5))  # measured on the readable plates of three nights
def ours(boxes_, car, w, h):
    """Which of the plates belongs to the car the photo is about: inside it, not too small against it; the largest of those"""
    out = []
    for b in boxes_:
        x, y, high = (b[0] + b[2]) / 2 / w, (b[1] + b[3]) / 2 / h, (b[3] - b[1]) / h
        if car:
            if not (car[0] - .01 <= x <= car[0] + car[2] + .01 and car[1] + .18 * car[3] <= y <= car[1] + car[3] + .01) or high < .05 * car[3]: continue
        elif b[4] < .6: continue
        out.append(b)
    return sorted(out, key=lambda b: -(b[2] - b[0]) * (b[3] - b[1]) * min(1, b[4] / .5))
def frame_of(q): return [*q.min(0), *q.max(0)]
def peeks(rgb, quad, W):
    """Does something light look out along one side, with the car behind it again? Then the plate itself lies a little beside what was drawn over it"""
    g = rgb.astype(np.float32) @ LUMA; M = homography(quad, W, H); t = np.linspace(.08, .92, 32); f = lambda d: np.full(32, d); side = lambda d: np.stack([sample(g, M, u, v) for u, v in ((t * W, f(-d)), (f(W + d), t * H), (t * W, f(H + d)), (f(-d), t * H))])
    near, far, inner = np.max([side(d) for d in (5., 8., 11., 14.)], 0), np.min([side(d) for d in (24., 30.)], 0), side(-9.); body = np.percentile(np.stack([side(d) for d in (24., 40., 60., 80.)]), 80)
    return float(((near > far + 55) & (near > inner + 25) & (near > max(120, 1.5 * body))).mean(1).max())  # on a white car all is light around it: that is only the car
# what may hang there: the usual plate or the long one, bare or in a holder (which reaches 6 past it, and 14 below: order.ts), and how high the metal is against its car
SHEET = {'us': (202., 100.), 'long': (473., 100.), 'us+': (214., 120.), 'long+': (485., 120.)}
HIGH = {'us': .11, 'long': .078}
def one(rgb, b, car):
    """One plate: {quad, kind, read, ...}, or {why} where it is better to leave the photo alone"""
    h, w = rgb.shape[:2]; long_side = max(h, w)
    if b[2] - b[0] < 27: return {'why': 'too small'}
    if b[0] < 2 or b[1] < 2 or b[2] > w - 2 or b[3] > h - 2: return {'why': 'cut by the photo'}
    S = seek(rgb, b)
    if not S: return {'why': 'no edges'}
    yaw, whole = turned(b, car, w), car and car[1] > .015 and car[1] + car[3] < .985
    def odd(q, name):
        """how a sheet would hang to be seen like this, and at the end: how odd that is, for this car too"""
        W, H_ = SHEET[name]; side = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1); need = (side[0] + side[2]) / (side[1] + side[3]) / (W / H_)
        if not .2 < need < 1.6: return 1., 0., 0., 0., 999., 999.
        r = pose(q, W, H_, long_side); o = r[4] + (0 if yaw is None else ((abs(r[1]) - abs(yaw)) / 16) ** 2) + (1.5 if name[-1] == '+' else 0)
        if whole: o += (np.log((side[1] + side[3]) / 2 / (H_ / 100) / (car[3] * h) / HIGH[name.strip('+')]) / .22) ** 2
        return (*r, float(o))
    P, K = [], []
    for c in S:
        p = {n: odd(c['quad'], n) for n in SHEET}; us, eu = p['us'][5], p['long'][5]; P.append(p); K.append(('us',) if us + 3 < eu else ('eu', 'logo') if eu + 12 < us else ('us', 'eu', 'logo'))
    R = printed(rgb, [c['quad'] for c in S], K); say = {'box': b, 'edges': S, 'poses': P, 'lines': R, 'yaw': yaw}
    # one: its lines can be read
    for r in R[:3]:
        if worth(r) < .4 or share(frame_of(r['quad']), b) < .66: continue
        us = r['kind'] == 'us'; p = odd(r['quad'], 'us' if us else 'long')
        if p[0] > .036 and min(r['seen']) < .85: continue
        # where a line is missing it may as well be the other kind: then the way it hangs decides
        if min(r['seen']) < .6 and p[5] > odd(r['quad'], 'long' if us else 'us')[5] + 3: continue
        return {**say, 'quad': r['quad'], 'kind': r['kind'], 'read': True, 'pose': p, 'sure': worth(r)}
    # two: only its four edges, and they have to be a plate's
    best, why, lean = None, 'edges not clear', None if yaw is None else float(np.cos(np.radians(yaw)))
    for c, all_ in zip(S, P):
        a, i, name = np.array(c['agree']), share(frame_of(c['quad']), b), min(all_, key=lambda n: all_[n][5]); p, long_ = all_[name], name[0] == 'l'; crisp = a.min() > .85
        if i < (.7 if a.mean() > .85 else .8) or a.min() < .48 or a.mean() < .6 or np.mean(c['scatter']) > max(.42, .0035 * (b[2] - b[0])): continue
        turn = float(np.cos(np.radians(p[1])))
        if p[0] > (.03 if b[2] - b[0] > 90 else .036) or p[2] > 25 or p[4] > (12 if b[4] > .8 else 9): why = 'no plate has this shape'; continue
        if lean is not None and (turn < lean - .2 or (turn > lean + .3 and not crisp)): why = 'the car stands otherwise'; continue
        r, own = rim(rgb, c['quad'], SHEET[name][0]); q = float(a.mean() * (.5 + .5 * a.min()) * i ** 1.5 * np.exp(-(p[0] / .035) ** 2) * (.3 + .7 * min(r)) * (c['score'] / S[0]['score']) ** .5) * (1.15 if any(z['good'] > .85 and np.abs(z['quad'] - c['quad']).max() < .03 * np.ptp(c['quad'][:, 0]) for z in R) else 1)
        if best is None or q > best['sure']: best = {**say, 'quad': c['quad'], 'kind': 'long' if long_ else 'us', 'sheet': name, 'read': False, 'pose': p, 'sure': q, 'rim': r, 'edge': c}
    if best and b[4] < .25 and not (best['edge']['score'] > .6 and best['pose'][0] < .014 and abs(best['pose'][3]) < 4): best, why = None, 'perhaps not a plate'
    if best and min(best['rim']) < .35 and np.median(best['rim']) > .8: best, why = None, 'one side is somewhere else'
    if best:  # a rectangle drawn over it is not the plate: only where it is just as wide and as high as one would be there
        side = np.linalg.norm(np.roll(best['quad'], -1, 0) - best['quad'], axis=1); W, H_ = SHEET[best['sheet']]; turn = (side[0] + side[2]) / (side[1] + side[3]) / (W / H_) / (1 if lean is None else max(.3, lean)); drawn_ = inside(rgb, best['quad'], W)[2]
        if lean is not None and turn < (.8 if best['kind'] == 'us' else .84): best, why = None, 'too high for its width'
        elif drawn_ > .4 and peeks(rgb, best['quad'], W) > .4: best, why = None, 'the plate looks out from under it'
    if best and best['sheet'][-1] == '+':  # what was seen is as large as a holder: the metal lies in it
        W, H_ = SHEET[best['sheet']]; M = homography(best['quad'], W, H_); best |= {'outer': best['quad'], 'holder': True, 'quad': np.array([(lambda q: q[:2] / q[2])(M @ np.array([u, v, 1.])) for u, v in ((6, 6), (W - 6, 6), (W - 6, 106), (6, 106))])}
    return best or {**say, 'why': why}
def look(rgb, car=None):
    h, w = rgb.shape[:2]; B = ours(boxes(Image.fromarray(rgb)), car, w, h)
    if not B: return {'why': 'no plate'}
    for b in B[:2]:
        r = one(rgb, b, car)
        if 'quad' in r: r['light'] = light(rgb, r, car); r['soft'] = soft(rgb, r); r['code'] = pack(r, w, h); return r
    return r

# ---------------------------------------------------------------- the light there
def inside(rgb, quad, W):
    """The colours within the frame, without the strip at its end (0 to 1), and how much of it is one single colour, as only a finger on a screen makes it: (colours, their light, that share, that colour)"""
    u, v = np.meshgrid(np.linspace(8, W * .86, 90), np.linspace(8, 92, 45)); F = sample(rgb.astype(np.float32) / 255, homography(quad, W, H), u, v).reshape(-1, 3); L = F @ LUMA; most = np.bincount((L * 255).astype(int)).argmax() / 255; c = np.median(F[np.abs(L - most) < 1.6 / 255], 0)
    return F, L, float((np.abs(F - c).max(1) < 4 / 255).mean()), c
def light(rgb, r, car):
    """What white and what black look like there. From the plate itself where it can be read; from the card or the smear on it, if that is about as light as a plate would be there;
    otherwise from the car around it (learnt on 51 readable plates of 18 cars: nine of ten within a third)"""
    a = rgb.astype(np.float32) / 255; g = a @ LUMA; h, w = g.shape; x, y, ww, hh = car or (0, 0, 1, 1); c = g[max(0, int(y * h)):max(1, int((y + hh) * h)), max(0, int(x * w)):max(1, int((x + ww) * w))]
    ln = lambda z, k: float(np.log(max(.02, np.percentile(z, k)))); told = float(np.clip(np.exp(-.284 - .217 * (ln(c, 50) + 1.272) + .835 * (ln(c, 98) + .16) + .202 * (ln(g, 50) + .869)), .28, .94))
    W = WIDE['us' if r['kind'] == 'us' else 'eu']; F, L, painted, one_ = inside(rgb, r['quad'], W); wide = np.linalg.norm(r['quad'][1] - r['quad'][0])
    # what lies around it: nothing there is much lighter than a white plate would be, and in warm light it is warm too
    k = .35 if W < 300 else .18; u, v = np.meshgrid(np.linspace(-W * k, W * (1 + k), 80), np.linspace(-90, 190, 80)); m = (u < -14) | (u > W + 14) | (v < -16) | (v > 124); R = sample(a, homography(r['quad'], W, H), u[m], v[m]); rl = R @ LUMA; told = float(np.clip(max(told, np.percentile(rl, 80)), .28, .95))
    warm = R[rl >= np.percentile(rl, 85)].mean(0); said = told * np.array([1., 1., np.clip(.97 + .2 * (warm[2] / max(.02, warm @ LUMA) - 1), .88, 1.06)])
    # a red or a blue scribble, and the one colour of an eraser, say nothing about the light: only what is left of the plate does
    clean = np.ptp(F, axis=1) < .43
    if painted > .3: clean &= np.abs(F - one_).max(1) >= 12 / 255
    left = clean.mean(); G = F[clean] if left > .06 else F; own = np.array([np.percentile(G[:, k], 78 if r['read'] else 90) for k in range(3)]); n = float(own @ LUMA); tint = own / max(.02, n)
    if r['read'] and left > .3: white, black = own, float(np.percentile(L[clean], 1.5)) / n
    elif left > .06 and .8 * told < n < 1.7 * told and tint.max() / tint.min() < 1.3: white, black = tint.clip(.86, 1.14) * float(min(n, told * 1.3)), .2
    else: white, black = said, .2
    # light is bluer or yellower, hardly ever greener or redder: that comes from print
    white = np.array(white, float); m = (white[0] + white[2]) / 2 - white[1]; much = (.08 if r['read'] else .02) * white[1]; white[1] += m - np.clip(m, -much, much)
    k = float(np.clip((wide - 60) / 40, 0, 1)); black = float(np.clip(.2 * (1 - k) + black * k, .06, .42))  # small ones: their black is mixed with white before it reaches us
    return {'white': white.clip(0, 1), 'black': black * float(white @ LUMA), 'told': told, 'own': n, 'painted': painted}
def soft(rgb, r):
    """How blurred the photo is around the plate, in its pixels: the width of its strongest edges. A sharp photo has .5 to .6 of its own"""
    q = r['quad']; h, w = rgb.shape[:2]; (x0, y0), (x1, y1) = q.min(0), q.max(0); W, Hh = x1 - x0, y1 - y0; X, Y = max(0, int(x0 - .7 * W - 12)), max(0, int(y0 - 1.6 * Hh - 12)); g = rgb[Y:int(y1 + 1.6 * Hh + 12), X:int(x1 + .7 * W + 12)].astype(np.float32) @ LUMA
    gy, gx = np.zeros_like(g), np.zeros_like(g); gy[1:-1] = (g[2:] - g[:-2]) / 2; gx[:, 1:-1] = (g[:, 2:] - g[:, :-2]) / 2; m = np.hypot(gx, gy); c = np.zeros(m.shape, bool); i = slice(6, -6); s = m[i, i]
    if min(g.shape) < 24: return 0.
    c[i, i] = np.where(np.abs(gx)[i, i] > np.abs(gy)[i, i], (s >= m[6:-6, 5:-7]) & (s > m[6:-6, 7:-5]), (s >= m[5:-7, 6:-6]) & (s > m[7:-5, 6:-6]))
    if not r['read']: c[max(0, int(y0 - Y) - 1):int(y1 - Y) + 2, max(0, int(x0 - X) - 1):int(x1 - X) + 2] = False  # what somebody painted there says nothing about the lens
    if c.sum() < 40: return 0.
    c &= m >= max(10., np.percentile(m[c], 88)); y, x = np.nonzero(c); nx, ny = gx[c] / m[c], gy[c] / m[c]; o = np.arange(-5, 5.01, .5); P = at(g, x[:, None] + .5 + nx[:, None] * o, y[:, None] + .5 + ny[:, None] * o); d = np.diff(P, axis=1); mid = d.shape[1] // 2
    up = d > .06 * d[:, mid - 1:mid + 1].max(1, keepdims=True); back, on = np.cumprod(up[:, :mid][:, ::-1], 1).sum(1), np.cumprod(up[:, mid:], 1).sum(1); k = np.arange(len(P)); rise = P[k, mid + on] - P[k, mid - back]; ok = rise > 25
    if ok.sum() < 20: return 0.
    wide = float(np.percentile((rise / np.maximum(1e-3, d[:, mid - 2:mid + 2].max(1) / .5) / 2.5066)[ok], 30)); return round(1.1 * max(0., wide ** 2 - .6 ** 2) ** .5 * 700 / w, 2)

# ---------------------------------------------------------------- the answer
B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
def pack(r, w, h):
    """src/app/regplate/spot.ts reads this"""
    two = lambda v: (lambda n: B64[n >> 6] + B64[n & 63])(int(np.clip(round((v + .125) / 1.25 * 4095), 0, 4095))); one = lambda n: B64[int(np.clip(round(n), 0, 63))]
    kind = {'us': 0, 'long': 1, 'eu': 2, 'logo': 3}[r['kind']]; sure = int(np.clip(round((4 + 3 * r['sure']) if r['read'] else 1 + 5 * r['sure']), 0, 7))
    return ''.join(two(x / w) + two(y / h) for x, y in r['quad']) + ''.join(one(c * 63) for c in r['light']['white']) + one(r['light']['black'] * 252) + one(r['soft'] * 20) + one(kind + 4 * bool(r.get('holder')) + 8 * sure)

def open_(file):
    im = Image.open(file)
    if im.width > 1000: im = im.resize((700, round(im.height * 700 / im.width)), Image.LANCZOS)
    return np.asarray(im.convert('RGB'))
if __name__ == '__main__':
    if sys.argv[1:] == ['--serve']:
        for line in sys.stdin:
            u = ''
            try: q = json.loads(line); u = q['u']; r = look(open_(q['file']), q.get('car')); print(json.dumps({'u': u, 'code': r.get('code', ''), 'why': r.get('why')}), flush=True)
            except Exception as e: print(json.dumps({'u': u, 'code': '', 'why': f'{type(e).__name__}: {e}'}), flush=True)
    else:
        for f in sys.argv[1:]:
            r = look(open_(f)); print(f, r.get('why') or '', {k: (np.round(v, 3).tolist() if isinstance(v, (np.ndarray, float, tuple)) else v) for k, v in r.items() if k in ('code', 'kind', 'read', 'sure', 'quad', 'holder', 'soft', 'light', 'pose', 'box')})
