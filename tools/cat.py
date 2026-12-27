"""Prozedurale Ragdoll-Katze: Pose -> weiche Koerperflaeche + Haarstraehnen -> Cycles."""
import numpy as np, bpy, math
F = np.float32; DENS = 1.9
A = lambda *v: np.array(v, dtype=np.float64)
def nrm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def lerp(a, b, t): return a + (b - a) * t
def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

WHITE = A(.95, .91, .85); CREAM = A(.80, .68, .52); BEIGE = A(.48, .34, .215)
SEAL = A(.034, .020, .014); BROWN = A(.135, .080, .050); COAT = A(.27, .165, .095); TAILD = A(.070, .043, .029); PINK = A(.72, .30, .27); NOSE = A(.040, .026, .024)

def rot(yaw=0, pitch=0, roll=0):
    y, p, r = np.radians([yaw, pitch, roll])
    Rz = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]])
    Ry = np.array([[math.cos(p), 0, -math.sin(p)], [0, 1, 0], [math.sin(p), 0, math.cos(p)]])  # +pitch = Nase hoch
    Rx = np.array([[1, 0, 0], [0, math.cos(r), -math.sin(r)], [0, math.sin(r), math.cos(r)]])
    return Rz @ Ry @ Rx

# ---------------------------------------------------------------- Pose
STAND = dict(
    pelvis=A(-.98, 0, 1.60), mid=A(0, 0, 1.60), chest=A(.92, 0, 1.63),
    head=A(1.55, 0, 2.52), hrot=A(0, 0, 0),
    fl=A(1.10, .27, 0), fr=A(1.10, -.27, 0), hl=A(-1.12, .30, 0), hr=A(-1.12, -.30, 0),
    wl=A(-.03, 0, .30), wr=A(-.03, 0, .30),        # Handgelenk relativ zur Pfote
    ml=A(-.25, 0, .46), mr=A(-.25, 0, .46),        # Ferse relativ zur Pfote
    pl=A(1, 0, 0), pr=A(1, 0, 0),                  # Pfotenrichtung vorn
    kl=A(1, .25, .2), kr=A(1, -.25, .2),           # Knierichtung
    el=A(-1, .1, 0), er=A(-1, -.1, 0),             # Ellbogenrichtung
    tail=np.array([[-1.42, 0, 1.78], [-1.85, 0, 1.92], [-2.15, 0, 2.35], [-2.25, 0, 2.9], [-2.05, 0, 3.3]], float),
    lid=A(1.0), gaze=A(0, 0), mouth=A(0.0), ear=A(0.0, 0.0), body=A(0, 0, 0), off=A(0, 0, 0), puff=A(1.0))
def P(base=None, **kw):
    d = {k: np.array(v, float) for k, v in (base or STAND).items()}
    for k, v in kw.items(): d[k] = np.array(v, float).reshape(d[k].shape)
    return d
def mix(a, b, t): return {k: lerp(a[k], b[k], t) for k in a}

def ik(a, c, l1, l2, pole):
    d = c - a; D = np.linalg.norm(d); mx = (l1 + l2) * .995
    if D > mx: s = D / mx; l1 *= s; l2 *= s
    lo = abs(l1 - l2) * 1.02 + 1e-3
    if D < lo: D = lo
    u = nrm(d); p = nrm(pole - u * (pole @ u))
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); h = math.sqrt(max(l1 * l1 - x * x, 0))
    return a + u * x + p * h

def catmull(pts, n):
    p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]]); out = []
    for s in np.linspace(0, len(pts) - 1 - 1e-6, n):
        i = int(s); t = s - i; a, b, c, d = p[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)

# ---------------------------------------------------------------- Teile
class Part:
    def __init__(s, name, a, b, ra, rb, k, hint, ln, lift, n, kind, grp='body'):
        s.name, s.a, s.b, s.ra, s.rb, s.k, s.ln, s.lift, s.n, s.kind, s.grp = name, np.asarray(a, float), np.asarray(b, float), ra, rb, k, ln, lift, int(n * DENS), kind, grp
        ax = b - a; s.L = np.linalg.norm(ax); s.ax = ax / (s.L + 1e-9)
        h = hint - s.ax * (hint @ s.ax); s.u = nrm(h); s.v = np.cross(s.ax, s.u)

def parts_of(P_):
    q = P_; L = []; up = A(0, 0, 1); pf = float(q['puff'][0]) if q['puff'].ndim else float(q['puff'])
    pe, mi, ch, hd = q['pelvis'], q['mid'], q['chest'], q['head']
    def dorsal(a, b):
        d = nrm(b - a); return nrm(A(-d[2], 0, d[0]) + A(0, 0, 1e-3))
    add = lambda *a, **k: L.append(Part(*a, **k))
    add('bodyB', mi, pe, .54, .56, .25, dorsal(pe, mi), .38 * pf, .30, 17000, 'bodyB')
    add('bodyF', ch, mi, .55, .54, .25, dorsal(mi, ch), .38 * pf, .30, 17000, 'bodyF')
    hr = rot(*q['hrot']); nb = hd + hr @ A(-.25, 0, -.25)
    add('neck', nb, ch + A(.12, 0, .05), .48, .55, .25, dorsal(ch, nb) if abs((nb - ch)[0]) + abs((nb - ch)[2]) > .1 else up, .60 * pf, .34, 15000, 'neck')
    for s, f, w, pd, e in ((1, 'fl', 'wl', 'pl', 'el'), (-1, 'fr', 'wr', 'pr', 'er')):
        sh = ch + A(.08, .30 * s, -.18); ft = q[f] + A(0, 0, .13); wr = ft + q[w]
        el = ik(sh, wr, .66, .64, q[e]); d = nrm(q[pd])
        add('arm' + f, sh, el, .30, .21, .15, d, .24, .25, 3000, 'arm')
        add('fore' + f, el, wr, .20, .155, .07, d, .18, .22, 3300, 'fore')
        add('wri' + f, wr, ft, .155, .15, .05, d, .11, .2, 1700, 'wri')
        add('paw' + f, ft, ft + d * .17 , .15, .145, .04, up if abs(d[2]) < .8 else A(-1, 0, 0), .06, .2, 1900, 'paw')
    for s, f, m, kn in ((1, 'hl', 'ml', 'kl'), (-1, 'hr', 'mr', 'kr')):
        hp = pe + A(-.08, .30 * s, -.05); ft = q[f] + A(0, 0, .13); hk = ft + q[m]
        k_ = ik(hp, hk, .78, .74, q[kn]); d = nrm(-(q[m] * A(1, 1, 0)) + 1e-6)
        add('thigh' + f, hp, k_, .46, .30, .18, A(-1, 0, 0), .36 * pf, .28, 6500, 'thigh')
        add('shin' + f, k_, hk, .28, .15, .10, A(-1, 0, 0), .26, .25, 3500, 'shin')
        add('meta' + f, hk, ft, .145, .14, .06, A(1, 0, .1), .11, .2, 1900, 'leg')
        add('paw' + f, ft, ft + d * .19, .15, .145, .04, up, .06, .2, 1900, 'paw')
    T = catmull(q['tail'], 9)
    for i in range(8):
        r0, r1 = (np.interp([i / 8, (i + 1) / 8], [0, .2, .7, 1], [.17, .15, .15, .09]))
        d = nrm(T[i + 1] - T[i]); h = np.cross(d, A(0, 1, 0)); h = h if np.linalg.norm(h) > .2 else A(1, 0, 0)
        add('tail%d' % i, T[i], T[i + 1], r0, r1, .05, h, (.36 + .12 * math.sin(math.pi * min(1, (i + 1) / 8))) * pf, .42, 3000, 'tail%d' % i)
    H = lambda *v: hd + hr @ A(*v)
    def hp_(name, a, b, ra, rb, k, ln, n): L.append(Part(name, H(*a), H(*b), ra, rb, k, hr @ A(0, 0, 1) if abs(a[2] - b[2]) < .3 else hr @ A(1, 0, 0), ln, .25, n, 'head', 'head'))
    mo = float(q['mouth'][0]) if q['mouth'].ndim else float(q['mouth'])
    hp_('skull', (-.10, .10, .04), (-.10, -.10, .04), .70, .70, .2, .13, 12000)
    hp_('fore', (.18, .14, .10), (.18, -.14, .10), .52, .52, .2, .10, 7000)
    for s in (1, -1): hp_('cheek%d' % s, (.10, .36 * s, -.24), (.38, .24 * s, -.26), .40, .28, .16, .20, 5000)
    hp_('bridge', (.42, 0, .10), (.80, 0, -.13), .24, .12, .13, .045, 3500)
    for s in (1, -1): hp_('muz%d' % s, (.62, .13 * s, -.27), (.76, .11 * s, -.27), .19, .155, .06, .06, 2600)
    hp_('chin', (.50, 0, -.42 - .10 * mo), (.68, 0, -.43 - .16 * mo), .17, .12, .06, .08, 1800)
    return L, hd, hr

EYES = [(A(.525, .315 * s, .045), s) for s in (1, -1)]; ER = .245
def eye_frame(s):
    R = rot(13 * s, 3, 0); f = R @ A(1, 0, 0); u = R @ A(0, 1, 0) * s
    c, si = math.cos(math.radians(2)), math.sin(math.radians(2)); up = R @ A(0, 0, 1)
    return f, u * c + up * si, up * c - u * si        # vorn, zum aeusseren Winkel, oben

def rc_sdf(p, P):
    d = p - P.a.astype(F); h = np.clip((d @ P.ax.astype(F)) / max(P.L, 1e-6), 0, 1)
    q = d - (h * P.L)[:, None] * P.ax.astype(F)
    return np.sqrt(np.einsum('ij,ij->i', q, q)) - (P.ra + (P.rb - P.ra) * h)
def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def field(p, prims, hd, hr, carve):
    f = None
    for P in prims:
        g = rc_sdf(p, P); f = g if f is None else smin(f, g, P.k)
    if carve:
        for c, s in EYES:
            g = np.linalg.norm(p - (hd + hr @ c).astype(F), axis=1) - (ER + .012); f = np.maximum(f, -g)
    return f
def project(p, prims, hd, hr, carve, level=0., it=2):
    e = F(.006); f0 = None
    for _ in range(it + 1):
        f = field(p, prims, hd, hr, carve); f0 = f if f0 is None else f0
        G = np.stack([field(p + np.eye(3, dtype=F)[i] * e, prims, hd, hr, carve) - f for i in range(3)], 1); n = nrm(G)
        if _ < it: p = p - n * np.clip(f - level, -.25, .25)[:, None] * .95
    return p.astype(F), n.astype(F), f0

def nearp(P, prims, m=.42):
    c = (P.a + P.b) / 2; r = P.L / 2 + max(P.ra, P.rb)
    return [Q for Q in prims if np.linalg.norm((Q.a + Q.b) / 2 - c) - r - Q.L / 2 - max(Q.ra, Q.rb) < m]
def fnear(P, p, prims):
    q = nearp(P, prims); return field(p, q, None, None, False) if q else np.full(len(p), 9., F)
def sample(P, n, rng):
    tot = P.ra + P.L + P.rb if False else None
    t = rng.random(n); th = rng.random(n) * 2 * np.pi; return t, th
def on_part(P, t, th, L0, ends=(1, 1)):
    ea, eb = P.ra * ends[0], P.rb * ends[1]; x = -ea + t * (ea + L0 + eb)
    ta = x < 0; tb = x > L0; tau = np.clip(x / max(L0, 1e-6), 0, 1)
    r = P.ra + (P.rb - P.ra) * tau
    r = np.where(ta, np.sqrt(np.maximum(P.ra ** 2 - x ** 2, 0)), r); r = np.where(tb, np.sqrt(np.maximum(P.rb ** 2 - (x - L0) ** 2, 0)), r)
    ax = np.where(ta, x, np.where(tb, P.L + (x - L0), tau * P.L))
    return P.a + ax[:, None] * P.ax + (r * np.cos(th))[:, None] * P.u + (r * np.sin(th))[:, None] * P.v, tau

def noise(p, f, seed):
    r = np.random.default_rng(seed); o = 0
    for i in range(5):
        k = r.normal(size=3) * f; o = o + np.sin(p @ k + r.random() * 6.28)
    return o / 5

def blend(a, b, t): return a * (1 - t[:, None]) + b * t[:, None]
def full(c, n): return np.tile(c, (n, 1))
def head_color(l):
    """l: Kopfkoordinaten. Dunkle Maske, helle Flecken ueber den Augen, cremefarbener Scheitel, weisses Kinn."""
    n = len(l); x, y, z = l.T; nz = noise(l, 7, 3); ay = np.abs(y) + .03 * nz
    c = blend(full(BEIGE, n), full(CREAM, n), sstep(.15, -.35, x) * .9)                      # Wangen -> Hinterkopf
    c = blend(c, full(CREAM * 1.05, n), sstep(.42, .62, z + .04 * nz) * .9)                   # Scheitel
    c = blend(c, full(BEIGE * 1.25, n), np.exp(-((ay - .36) / .17) ** 2 - ((z - .40) / .12) ** 2) * (x > .1) * .9)   # ueber den Augen
    eye = np.sqrt(((ay - .35) / .42) ** 2 + ((z + .10) / .36) ** 2)
    stripe = np.sqrt((ay / np.interp(z, [-.5, -.1, .2, .6], [.42, .28, .25, .20])) ** 2 + (np.maximum(z - .34, 0) / .32) ** 2)
    muz = np.sqrt((ay / .40) ** 2 + ((z + .24) / .22) ** 2 + (np.maximum(.55 - x, 0) / .35) ** 2)
    m = np.minimum(np.minimum(eye, stripe), muz); fr = sstep(.02, .28, x)
    c = blend(c, full(BROWN, n), sstep(1.35, 1.0, m) * fr); c = blend(c, full(SEAL, n), sstep(1.08, .72, m) * fr)
    c = blend(c, full(WHITE, n), sstep(-.37, -.42, z) * sstep(.24, .16, np.abs(y)) * sstep(.35, .5, x))              # Kinn
    c = blend(c, full(WHITE * .97, n), sstep(-.36, -.52, z) * sstep(.55, .35, x))
    return c
def color(kind, th, tau, rest):
    n = len(th); nz = noise(rest, 3, 1); dors = np.cos(th) + .22 * nz; fl = .5 + .5 * noise(rest, 8, 6)
    coat = blend(full(COAT, n), full(BEIGE, n), np.clip(fl * 1.1 - .35, 0, 1)); coat = blend(coat, full(BROWN, n), np.clip(.5 - fl, 0, 1) * 1.1)
    if kind.startswith('body'):
        if kind == 'bodyF': coat = blend(coat, full(BEIGE * 1.25, n), sstep(.45, .05, tau + .15 * nz) * sstep(.75, .1, dors) * .8)
        return blend(coat, full(WHITE, n), sstep(-.58, -.95, dors + .30 * noise(rest, 4, 12)))
    if kind == 'neck': return blend(full(WHITE, n), full(CREAM * 1.08, n), sstep(.1, .9, dors) * .7)
    if kind == 'thigh': return blend(coat, full(WHITE, n), sstep(.78, 1.12, tau + .2 * nz))
    if kind == 'shin': return blend(coat, full(WHITE, n), sstep(-.05, .45, tau + .25 * nz))
    if kind == 'arm': return blend(blend(coat, full(BROWN, n), sstep(.1, .5, tau)), full(SEAL * 1.5, n), sstep(.45, .95, tau))
    if kind == 'fore': return full(SEAL * 1.5, n)
    if kind == 'wri': return blend(full(SEAL * 1.5, n), full(WHITE, n), sstep(.25, .55, tau + .12 * nz))
    if kind.startswith('tail'):
        i = int(kind[4]); g = sstep(0, 1.6, np.full(n, i) + tau); c = blend(coat, full(TAILD, n), g); return blend(c, full(BEIGE * .8, n), np.clip(fl - .62, 0, 1) * 1.3 * sstep(.6, -.6, np.cos(th)))
    return full(WHITE, n)

# ---------------------------------------------------------------- Aufbau
RNG = {}
def rest_params(L):
    for P in L:
        if P.name not in RNG:
            r = np.random.default_rng(abs(hash_(P.name))); t, th = sample(P, P.n, r)
            RNG[P.name] = dict(t=t, th=th, L0=max(P.L, .02), len=r.uniform(.72, 1.12, P.n), j=r.normal(size=(P.n, 3)), sh=r.uniform(.80, 1.12, P.n), id=r.random(P.n))
def hash_(s): return sum((i + 1) * 131 * ord(c) for i, c in enumerate(s))

NP_ = 6
def build(pose, dens=1.0):
    L, hd, hr = parts_of(pose); rest_params(L)
    body = [p for p in L if p.grp == 'body']; head = [p for p in L if p.grp == 'head']
    Rb = rot(*pose['body']); grav = (Rb.T @ A(0, 0, -1))
    roots, nors, combs, lens, lifts, cols, js, rads = [], [], [], [], [], [], [], []
    sv, sf, sc = [], [], []; vo = 0
    for grp, prims in (('body', body), ('head', head)):
        pts, meta, sk = [], [], []
        for P in prims:
            g = RNG[P.name]; m = P.n; p, tau = on_part(P, g['t'][:m], g['th'][:m], g['L0']); pts.append(p); meta.append((P, g, m, tau))
            nt, na = (22, 28); tt = np.linspace(0.0, 1.0, nt); aa = np.arange(na) / na * 2 * np.pi
            T_, A_ = np.meshgrid(tt, aa, indexing='ij'); s_, tau_ = on_part(P, T_.ravel(), A_.ravel(), g['L0']); sk.append((P, s_, tau_, A_.ravel(), nt, na))
        res = [project(q_.astype(F), nearp(me_[0], prims), hd, hr, grp == 'head') for q_, me_ in zip(pts, meta)]
        pr, nn, f0 = (np.concatenate(z) for z in zip(*res)); cut = np.cumsum([0] + [len(q_) for q_ in pts])
        def other(ps): return np.concatenate([fnear(me_[0], pr[cut[i]:cut[i + 1]], ps) for i, me_ in enumerate(meta)])
        keep = np.clip((f0 + (.17 if grp == 'body' else .13)) / .06, 0, 1)
        if grp == 'body':
            fh = other(head); keep = keep * np.clip((fh + .12) / .08, 0, 1)
        else:
            fb = other(body); keep = keep * np.clip((fb + .10) / .08, 0, 1)
        o = 0
        for P, g, m, tau in meta:
            sl = slice(o, o + m); o += m; r_, n_ = pr[sl].astype(float), nn[sl].astype(float)
            ln = P.ln * g['len'][:m] * keep[sl]; li = np.full(m, P.lift); cb = np.tile(P.ax, (m, 1))
            restp = np.stack([tau * g['L0'] + hash_(P.kind) % 7, np.cos(g['th'][:m]) * P.ra, np.sin(g['th'][:m]) * P.ra], 1)
            if P.kind == 'head':
                l = (r_ - hd) @ hr; c = head_color(l); nose = A(.86, 0, -.10)
                cbl = l - nose; cb = nrm(cbl) @ hr.T
                far = sstep(.45, 1.0, np.linalg.norm(cbl, axis=1)); ln = ln * (.45 + .75 * far)
                ln = ln * (1 + 1.0 * sstep(.38, .62, np.abs(l[:, 1])) * sstep(.05, -.25, l[:, 2]))
                for c_, s in EYES:
                    f, u, v = eye_frame(s); d = l - c_; du, dv, df = d @ u, d @ v, d @ f
                    rr = np.sqrt((du / 1.12) ** 2 + (dv) ** 2); front = df > 0
                    ln = np.where(front & (rr < ER * .93), 0, ln); near = sstep(.40, .24, rr) * front
                    ln = ln * (1 - .72 * near); away = nrm(np.outer(du, u) + np.outer(dv, v)) @ hr.T
                    cb = nrm(cb * (1 - .75 * near[:, None]) + away * .9 * near[:, None])
                nd = np.linalg.norm((l - A(.93, 0, -.155)) * A(.6, 1, 1.1), axis=1); ln = np.where(nd < .075, 0, ln)
            else:
                c = color(P.kind, g['th'][:m], tau, restp)
                if P.kind.startswith('body'): ln = ln * (1 + .30 * sstep(-.35, -.95, np.cos(g['th'][:m])))
                if P.kind == 'neck': ln = ln * (1 + .35 * sstep(.0, -.8, np.cos(g['th'][:m])))
                if P.kind.startswith('tail'): cb = nrm(cb + .0)
            c = c * g['sh'][:m, None]
            roots.append(r_); nors.append(n_); combs.append(cb); lens.append(ln); lifts.append(li); cols.append(c); js.append(g['j'][:m]); rads.append(np.full(m, .0052 if P.kind != 'head' else .0045))
        for P, s_, tau_, a_, nt, na in sk:
            q, n_, _ = project(s_.astype(F), nearp(P, prims), hd, hr, grp == 'head', level=-.035, it=2); q = q.astype(float)
            if P.kind == 'head': c = head_color((q - hd) @ hr) * .75
            else: c = color(P.kind, a_, tau_, np.stack([tau_ * RNG[P.name]['L0'] + hash_(P.kind) % 7, np.cos(a_) * P.ra, np.sin(a_) * P.ra], 1)) * .75
            sv.append(q); sc.append(c); i = np.arange((nt - 1) * na).reshape(nt - 1, na); jn = np.roll(i, -1, 1)
            sf.append(np.stack([i, jn, jn + na, i + na], -1).reshape(-1, 4) + vo); vo += len(q)
    # Ohren
    for s in (1, -1):
        er = pose['ear'][0 if s == 1 else 1]
        ev, ef, ec, eh = ear(s, er); w = hd + ev @ hr.T; sv.append(w); sc.append(ec); sf.append(ef + vo); vo += len(ev)
        r_, n_, cb, ln, c, j = eh; m = len(r_)
        roots.append(hd + r_ @ hr.T); nors.append(n_ @ hr.T); combs.append(cb @ hr.T); lens.append(ln); lifts.append(np.full(m, .15)); cols.append(c); js.append(j); rads.append(np.full(m, .006))
    roots, nors, combs, js, cols = map(np.vstack, (roots, nors, combs, js, cols)); lens, lifts, rads = map(np.concatenate, (lens, lifts, rads))
    k = lens > .012; roots, nors, combs, js, cols, lens, lifts, rads = [x[k] for x in (roots, nors, combs, js, cols, lens, lifts, rads)]
    tg = combs - nors * np.einsum('ij,ij->i', combs, nors)[:, None]; tg = nrm(tg)
    d = nrm(nors * lifts[:, None] + tg * (1 - lifts[:, None]) + js * .13)
    st = np.zeros((len(roots), NP_, 3)); st[:, 0] = roots - nors * .02; seg = (lens / (NP_ - 1))[:, None]; soft = np.clip(lens / .5, 0, 1.3)[:, None]
    for i in range(1, NP_):
        st[:, i] = st[:, i - 1] + d * seg; d = nrm(d + grav * .16 * soft + tg * .13 - nors * .05 + js * .05 * soft)
    prof = np.array([1, 1, .92, .78, .55, .15])
    return dict(st=st, rad=rads[:, None] * prof, col=cols, sv=np.vstack(sv), sf=np.vstack(sf), sc=np.vstack(sc), hd=hd, hr=hr, Rb=Rb, pose=pose)

EARC = {}
def ear(s, er):
    """Ohrmuschel in Kopfkoordinaten; er>0 = angelegt."""
    nu, nv = 25, 16; U, V = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing='ij')
    def surf(u, v, off=0):
        w = .36 * (1 - v) ** .60 * (1 - .10 * v); a = u * 1.15
        y = np.sin(a) / math.sin(1.15) * w; x = -np.cos(a) * w * .62 + .20 * (1 - v) * .9; z = .70 * v - .06 * (1 - u * u) * 0
        return np.stack([x - off, y, z], -1)
    R = rot(24 * s, 0, 0) @ rot(0, 4 - 50 * er, 0) @ rot(0, 0, -(17 + 26 * er) * s); base = A(-.02, .43 * s, .50 - .06 * er)
    X = lambda q: base + q @ R.T
    v = X(surf(U.ravel(), V.ravel())); idx = np.arange(nu * nv).reshape(nu, nv)
    f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    v2 = X(surf(U.ravel(), V.ravel(), .025)); c1 = np.tile(PINK * .16 + BROWN * .7, (len(v), 1)); c2 = np.tile(SEAL, (len(v), 1))
    if s not in EARC:
        r = np.random.default_rng(77 + s); m = 5200
        EARC[s] = (r.uniform(-1, 1, m), r.random(m) ** 1.25, r.uniform(.8, 1.15, m), r.normal(size=(m, 3)), r.uniform(-1, 1, 1000), r.random(1000) * .55, r.uniform(.6, 1.2, 1000), r.normal(size=(1000, 3)))
    a, b, le, j, a2, b2, le2, j2 = EARC[s]; e = .01
    def fr(a, b):
        q = surf(a, b); du = surf(np.clip(a, -.98, .98) + e, b) - surf(np.clip(a, -.98, .98), b); dv = surf(a, np.clip(b, 0, .97) + e) - surf(a, np.clip(b, 0, .97)); return q, nrm(np.cross(du, dv)), nrm(dv)
    q, n, dv = fr(a, b); n = np.where(((n * A(-1, 0, 0)).sum(1) < 0)[:, None], -n, n)
    q2, n2, dv2 = fr(np.sign(a2) * (1 - .25 * np.abs(a2) ** 2), b2); n2 = np.where(((n2 * A(1, 0, 0)).sum(1) < 0)[:, None], -n2, n2)
    inward = np.stack([np.full(1000, .35), -np.sign(a2) * .75, np.full(1000, .75)], 1)
    rr = np.vstack([X(q + n * .02), X(q2)]); nn = np.vstack([n, n2]) @ R.T; cb = np.vstack([dv, inward]) @ R.T
    c = np.vstack([np.tile(SEAL, (len(a), 1)) * le[:, None], blend(full(BEIGE, 1000), full(SEAL * 2, 1000), sstep(.05, .35, b2)) * le2[:, None]])
    return np.vstack([v, v2]), np.vstack([f, f + len(v)]), np.vstack([c1, c2]), (rr, nn, cb, np.concatenate([le * .085, le2 * (.17 - .16 * b2)]), c, np.vstack([j, j2]))

# ---------------------------------------------------------------- Blender
def material(name, attr=True, rough=.6, spec=.3, sheen=0, emit=0, color=None, coat=0, sss=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .02
    if attr:
        a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'col'; nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
        if emit: nt.links.new(a.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    else: b.inputs['Base Color'].default_value = (*color, 1)
    return m
M = {}
def setup(w=640, h=480, samples=48, scale=6.4, cz=2.02, gpu=True):
    OBJ.clear(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    if gpu:
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.refresh_devices()
        for d in p.devices: d.use = d.type == 'OPTIX'
        sc.cycles.device = 'GPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPTIX'
    except Exception: pass
    sc.cycles.max_bounces = 9; sc.cycles.transmission_bounces = 6; sc.cycles.diffuse_bounces = 6; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03
    try: sc.cycles_curves.shape = 'RIBBONS'
    except Exception: pass
    sc.render.film_transparent = True; sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = .25; sc.render.use_persistent_data = False
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = scale; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    e = math.radians(5); co.location = (0, -20 * math.cos(e), cz + 20 * math.sin(e)); co.rotation_euler = (math.radians(90) - e, 0, 0)
    def area(loc, tgt, size, power, col):
        import mathutils
        l = bpy.data.lights.new('a', 'AREA'); l.size = size; l.energy = power; l.color = col; o = bpy.data.objects.new('a', l); o.location = loc
        o.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
    area((-3.5, -7, 8), (0, 0, 1.5), 3.0, 760, (1, .96, .90)); area((6, -6, 3), (0, 0, 1.5), 5, 230, (.88, .94, 1)); area((1, 7, 6), (0, 0, 2), 4, 420, (1, .97, .93))
    for o in sc.collection.objects:
        if o.type == 'LIGHT': o.visible_glossy = False
    wo = bpy.data.worlds.new('w'); sc.world = wo; wo.use_nodes = True; bg = next(n for n in wo.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.85, .9, 1, 1); bg.inputs[1].default_value = .42
    M.clear(); M.update(hair=material('hair', rough=.55, spec=.25), skin=material('skin', rough=.9, spec=.05), eye=material('eye', rough=.25, spec=.5, emit=.22, coat=1), nose=material('nose', rough=.38, spec=.5), wh=material('wh', rough=.4), glint=material('glint', rough=1, spec=0, emit=1.2))
    nt = M['hair'].node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); a = next(n for n in nt.nodes if n.type == 'ATTRIBUTE'); ou = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .42
    nt.links.new(a.outputs['Color'], tr.inputs['Color']); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], ou.inputs['Surface'])
    return sc

OBJ = []
def clear():
    for o in OBJ:
        d = o.data; t = o.type; bpy.data.objects.remove(o)
        (bpy.data.hair_curves if t == 'CURVES' else bpy.data.meshes).remove(d)
    OBJ.clear()
def mesh(v, f, c, mat, smooth=True):
    me = bpy.data.meshes.new('m'); me.from_pydata(v.tolist(), [], f.tolist()); a = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.hstack([c, np.ones((len(c), 1))]).astype(F).ravel()); me.materials.append(M[mat])
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.update(); o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o); OBJ.append(o); return o
def curves(st, rad, col, mat):
    n, k, _ = st.shape; c = bpy.data.hair_curves.new('h'); c.add_curves([k] * n)
    c.attributes['position'].data.foreach_set('vector', st.astype(F).ravel()) if 'position' in c.attributes else c.position_data.foreach_set('vector', st.astype(F).ravel())
    r = c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT'); r.data.foreach_set('value', rad.astype(F).ravel())
    a = c.attributes.new('col', 'FLOAT_COLOR', 'CURVE'); a.data.foreach_set('color', np.hstack([col, np.ones((n, 1))]).astype(F).ravel())
    c.materials.append(M[mat]); o = bpy.data.objects.new('h', c); bpy.context.scene.collection.objects.link(o); OBJ.append(o); return o
def tube(pts, r, c, mat, sides=6):
    pts = np.asarray(pts, float); n = len(pts); r = np.broadcast_to(r, n); v = []
    for i in range(n):
        t = nrm(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]); a = nrm(np.cross(t, A(.3, .5, .81))); b = np.cross(t, a)
        for k in range(sides): v.append(pts[i] + r[i] * (math.cos(k * 2 * math.pi / sides) * a + math.sin(k * 2 * math.pi / sides) * b))
    f = [[i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k] for i in range(n - 1) for k in range(sides)]
    return mesh(np.array(v), np.array(f), np.tile(c, (len(v), 1)), mat)

def place(pose):
    """liefert Funktion Koerper->Welt"""
    R = rot(*pose['body']); piv = A(0, 0, 0)
    return lambda p: p @ R.T + pose['off']

def pose_R(pose): return rot(*pose['body'])

def make(pose, dens=1.0):
    clear(); B = build(pose, dens); W = place(pose); hd, hr = B['hd'], B['hr']; H = lambda l: W(hd + np.atleast_2d(l) @ hr.T)
    st = W(B['st'].reshape(-1, 3)).reshape(B['st'].shape)
    if pose.get('noground') is None: st[..., 2] = np.maximum(st[..., 2], .012)
    sv = W(B['sv']);
    if pose.get('noground') is None: sv[:, 2] = np.maximum(sv[:, 2], .02)
    curves(st, B['rad'], B['col'], 'hair'); mesh(sv, B['sf'], B['sc'], 'skin')
    lid = float(np.ravel(pose['lid'])[0]); gy, gp = pose['gaze']
    for c, s in EYES:
        f, u, v = eye_frame(s); nt, na = 90, 72; t = np.linspace(0, math.radians(120), nt); a = np.arange(na) / na * 2 * math.pi
        T, Q = np.meshgrid(t, a, indexing='ij'); T, Q = T.ravel(), Q.ravel()
        g = nrm(f + A(0, 1, 0) * math.tan(math.radians(gy)) + A(0, 0, 1) * math.tan(math.radians(gp)))
        gu = nrm(np.cross(A(0, 0, 1), g)); gv = np.cross(g, gu); q = np.outer(np.cos(T), g) + np.outer(np.sin(T) * np.cos(Q), gu) + np.outer(np.sin(T) * np.sin(Q), gv)
        deg = np.degrees(T); pr = np.sqrt((deg * np.cos(Q) / 31) ** 2 + (deg * np.sin(Q) / 35) ** 2)
        ir = deg / 57; strk = .5 + .5 * np.sin(Q * 37 + 3 * np.sin(Q * 11)) * np.sin(Q * 23)
        col = blend(full(A(.26, .42, .66), len(T)), full(A(.07, .14, .29), len(T)), sstep(.5, 1.0, ir)); col = col * (.8 + .4 * strk)[:, None]
        col = blend(col, full(A(.50, .68, .86), len(T)), sstep(.62, .40, ir) * .45); col = col * (1 + .5 * sstep(.2, -.9, np.sin(Q)))[:, None]
        col = blend(col, full(A(.004, .004, .01), len(T)), sstep(1.12, .96, pr)); col = blend(col, full(A(.01, .012, .03), len(T)), sstep(.93, 1.04, ir))
        idx = np.arange(nt * na).reshape(nt, na); jn = np.roll(idx, -1, 1); fc = np.stack([idx[:-1], jn[:-1], jn[1:], idx[1:]], -1).reshape(-1, 4)
        mesh(H(c + q * ER), fc, col, 'eye')
        if lid > .4:
            for off_, rad_ in ((A(-.34, 0, .42), .045), (A(.30, 0, -.30), .020)):
                gw = pose_R(pose) @ (hr @ g); dw = nrm(gw + off_); pl_ = W(hd + hr @ c) + dw * (ER + .004); a1 = nrm(np.cross(dw, A(.1, .2, .97))); a2 = np.cross(dw, a1)
                an = np.arange(16) / 16 * 2 * math.pi; vv = np.vstack([pl_ + dw * .006, pl_ + rad_ * (np.outer(np.cos(an), a1) + np.outer(np.sin(an), a2))])
                me_f = np.array([[0, 1 + k, 1 + (k + 1) % 16] for k in range(16)]); mesh(vv, me_f, np.ones((17, 3)), 'glint', False)
        # Lider: Kugelzweiecke zwischen den Augenwinkeln
        for up, a0, op, cl in ((1, 125, 47, -14), (-1, -125, -43, -16)):
            ph = np.radians(np.linspace(a0, lerp(cl, op, np.clip(lid, -.1, 1.15)), 14)); al = np.linspace(-1, 1, 25) * math.pi / 2
            X_, Y_ = np.meshgrid(ph, al, indexing='ij'); X_, Y_ = X_.ravel(), Y_.ravel()
            q = np.outer(np.sin(Y_), u) + np.outer(np.cos(Y_) * np.cos(X_), f) + np.outer(np.cos(Y_) * np.sin(X_), v); l = c + q * (ER + .014)
            cc = full(BROWN * 1.35, len(l)); idx = np.arange(14 * 25).reshape(14, 25); fc = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
            mesh(H(l), fc, cc, 'skin'); tube(H(c + q[-25:] * (ER + .016))[2:-2], .016 + .014 * max(0, 1 - 2 * max(lid, 0)), A(.012, .007, .006), 'skin')
            # kurze Haare auf den Lidern
            r = np.random.default_rng(5 + up); m = 1500; a_ = r.uniform(-1.45, 1.45, m); p_ = lerp(ph[-1], math.radians(75 * up), r.random(m)); w_ = np.cos(a_)
            q = np.outer(np.sin(a_), u) + np.outer(w_ * np.cos(p_), f) + np.outer(w_ * np.sin(p_), v); l = c + q * (ER + .014)
            dr = nrm(np.outer(np.full(m, up * 1.), v) + np.outer(np.sin(a_), u) * .7 - .2 * f + q * .35 + r.normal(size=(m, 3)) * .12)
            sd = np.linspace(0, .05, 4)[None, :, None]; s4 = l[:, None] + dr[:, None] * sd
            curves(H(s4.reshape(-1, 3)).reshape(m, 4, 3), np.tile([.005, .005, .004, .001], (m, 1)), full(BROWN * 1.45, m) * r.uniform(.85, 1.1, (m, 1)), 'hair')
    # Nase
    nu, nv = 24, 14; a = np.arange(nu) / nu * 2 * math.pi; b = np.linspace(-math.pi / 2, math.pi / 2, nv); Q, T = np.meshgrid(a, b, indexing='ij'); Q, T = Q.ravel(), T.ravel()
    y = np.cos(T) * np.cos(Q); z = np.cos(T) * np.sin(Q); x = np.sin(T); tri = .60 + .48 * sstep(-1, .6, z)
    l = np.stack([.905 + x * .052 - z * .012, y * .092 * tri, -.150 + z * .062], 1); cc = np.tile(NOSE, (len(l), 1))
    nd = np.minimum(np.linalg.norm((np.stack([y * tri, z], 1) - [.52, -.25]) * [1, 1.6], axis=1), np.linalg.norm((np.stack([y * tri, z], 1) - [-.52, -.25]) * [1, 1.6], axis=1)); cc = blend(cc, np.tile(A(.008, .005, .005), (len(l), 1)), sstep(.32, .16, nd))
    idx = np.arange(nu * nv).reshape(nu, nv); jn = np.roll(idx, -1, 0); mesh(H(l), np.stack([idx[:, :-1], jn[:, :-1], jn[:, 1:], idx[:, 1:]], -1).reshape(-1, 4), cc, 'nose')
    mo = float(np.ravel(pose['mouth'])[0]); dk = A(.012, .007, .006)
    tube(H([[.925, 0, -.20], [.925, 0, -.24], [.915, 0, -.275]]), .009, dk, 'nose')
    for s in (1, -1): tube(H([[.915, 0, -.275], [.905, .05 * s, -.325], [.875, .11 * s, -.345], [.80, .19 * s, -.335], [.72, .255 * s, -.30]]), [.010, .011, .010, .008, .004], dk, 'nose')
    if mo > .03:
        l = np.stack([.80 + x * .10, y * .135 * (.75 + .25 * mo), -.355 - .075 * mo + z * .10 * mo], 1); mesh(H(l), np.stack([idx[:, :-1], jn[:, :-1], jn[:, 1:], idx[:, 1:]], -1).reshape(-1, 4), np.tile(A(.10, .018, .02), (len(l), 1)), 'skin')
        l = np.stack([.86 + x * .055, y * .085, -.40 - .10 * mo + z * .035 * mo], 1); mesh(H(l), np.stack([idx[:, :-1], jn[:, :-1], jn[:, 1:], idx[:, 1:]], -1).reshape(-1, 4), np.tile(A(.75, .25, .25), (len(l), 1)), 'nose')
    # Schnurrhaare
    r = np.random.default_rng(9); W_ = []
    for s in (1, -1):
        for i in range(9):
            r0 = A(.80 - .05 * (i % 3), s * (.17 + .025 * (i % 3)), -.24 - .035 * (i // 3)); d = nrm(A(.12 - .16 * (i % 3), s * 1.0, .24 - .19 * (i // 3) + r.normal() * .05)); L = r.uniform(.62, .95); t = np.linspace(0, 1, 6)[:, None]; W_.append(r0 + d * t * L + A(-.10, 0, -.22) * t * t * L)
        for i in range(0):
            r0 = A(.55, s * (.24 + .05 * i), .36); d = nrm(A(.25, s * .45, .8)); t = np.linspace(0, 1, 6)[:, None]; W_.append(r0 + d * t * .42 + A(-.2, s * .06, -.08) * t * t)
    W_ = np.array(W_); curves(H(W_.reshape(-1, 3)).reshape(W_.shape), np.tile([.0055, .005, .0045, .004, .003, .001], (len(W_), 1)), np.tile(A(.95, .95, .95), (len(W_), 1)), 'wh')

def render(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
