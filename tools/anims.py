import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import cat
from cat import P, A, mix, rot
S = lambda x: math.sin(2 * math.pi * x); C = lambda x: math.cos(2 * math.pi * x)
ease = lambda t: t * t * (3 - 2 * t)

ST = P(body=(-28, 0, 0), hrot=(-20, 2, 0))
def tail_sit(t=0.):   # t -1..1 Schwanzspitze
    k = max(0, t) * .28
    return [[-.95, 0, .35], [-1.35, -.35, .2], [-1.0, -.95, .18], [-.3, -1.12 - .06 * t, .18 + k * .3], [.38, -.98 - .22 * t, .18 + k]]
def sit(yaw=-38, pitch=3, tl=0., **kw):
    d = dict(pelvis=(-.55, 0, .62), mid=(-.25, 0, 1.12), chest=(.22, 0, 1.66), head=(.52, yaw * .0012, 2.55 + pitch * .001), hrot=(yaw, pitch, 0),
             fl=(.55, .19, 0), fr=(.55, -.19, 0), hl=(.22, .52, 0), hr=(.22, -.52, 0), ml=(-.55, 0, .06), mr=(-.55, 0, .06),
             kl=(.7, .5, 1), kr=(.7, -.5, 1), tail=tail_sit(tl), body=(-50, 0, 0)); d.update(kw); return P(**d)
SIT = sit()
def loaf(**kw):
    d = dict(pelvis=(-.75, 0, .62), mid=(-.05, 0, .66), chest=(.55, 0, .68), head=(.98, -.05, 1.50), hrot=(-42, 2, 0), fl=(.95, .2, 0), fr=(.95, -.2, 0), wl=(-.18, 0, .04), wr=(-.18, 0, .04),
             hl=(-.35, .5, 0), hr=(-.35, -.5, 0), ml=(-.5, 0, .05), mr=(-.5, 0, .05), kl=(.7, .5, .6), kr=(.7, -.5, .6),
             tail=[[-1.2, 0, .4], [-1.6, -.4, .2], [-1.25, -.95, .18], [-.5, -1.12, .18], [.2, -1.02, .18]], body=(-32, 0, 0)); d.update(kw); return P(**d)
LOAF = loaf()
def sleep(b=0.): return loaf(pelvis=(-.72, .05, .58 + .02 * b), mid=(-.05, .08, .62 + .045 * b), chest=(.52, 0, .60 + .025 * b), head=(1.05, -.42, .72 + .012 * b), hrot=(-58, -12, -10), lid=0., fl=(.98, .15, 0), fr=(1.0, -.75, 0),
                             tail=[[-1.2, 0, .38], [-1.6, -.45, .2], [-1.2, -1.05, .18], [-.4, -1.25, .18], [.35, -1.2, .18]], ear=(.12, .12), puff=1 + .02 * b)
def flop(a=0., b=0., t=0., lid=.55, hy=0):
    return P(pelvis=(-.95, 0, 0), mid=(-.05, 0, .04), chest=(.75, 0, 0), head=(1.50, 0, -.02), hrot=(0 + hy, -80, 0),
             fl=(1.05, .22, -.98 + .16 * a), fr=(.92, -.22, -.95 - .16 * a), wl=(-.10, 0, .22), wr=(-.10, 0, .22), pl=(.3, 0, -1), pr=(.3, 0, -1),
             hl=(-.75, .36, -1.15 + .12 * b), hr=(-.92, -.34, -1.12 - .12 * b), ml=(-.35, 0, .32), mr=(-.35, 0, .32), kl=(1, .4, -.2), kr=(1, -.4, -.2),
             tail=[[-1.4, 0, .05], [-1.85, 0, -.05], [-2.2, .05, -.35 - .1 * t], [-2.45, .08, -.75 - .2 * t], [-2.4 + .2 * t, .1, -1.15 - .15 * t]], lid=lid, body=(-6, 0, -112), off=(-.1, 0, .66), ear=(.05, .05))
FLOP = flop()
def dangle(p=0.):
    a, b = S(p), C(p)
    d = P(pelvis=(-.02, 0, 1.02), mid=(-.08, 0, 1.68), chest=(.05, 0, 2.32), head=(.32, 0, 3.12), hrot=(-22, -4 + 2 * a, 0),
          fl=(.60 + .05 * a, .34, 1.22 + .04 * b), fr=(.60 - .05 * a, -.34, 1.22 - .04 * b), wl=(-.12, 0, .2), wr=(-.12, 0, .2), pl=(.6, 0, -.7), pr=(.6, 0, -.7),
          hl=(.50 + .07 * b, .32, .16 + .05 * a), hr=(.50 - .07 * b, -.32, .16 - .05 * a), ml=(-.28, 0, .34), mr=(-.28, 0, .34), pf=0) if False else None
    d = P(pelvis=(-.02, 0, 1.02), mid=(-.08, 0, 1.68), chest=(.05, 0, 2.32), head=(.32, 0, 3.12), hrot=(-22, -4 + 2 * a, 0),
          fl=(.60 + .05 * a, .34, 1.22 + .04 * b), fr=(.60 - .05 * a, -.34, 1.22 - .04 * b), wl=(-.12, 0, .2), wr=(-.12, 0, .2), pl=(.6, 0, -.7), pr=(.6, 0, -.7),
          hl=(.50 + .07 * b, .32, .16 + .05 * a), hr=(.50 - .07 * b, -.32, .16 - .05 * a), ml=(-.28, 0, .34), mr=(-.28, 0, .34),
          tail=[[-.35, 0, .80], [-.55, 0, .60], [-.48, 0, .38], [-.22 + .05 * a, 0, .24], [.08 + .1 * a, 0, .20]], body=(-52, 0, 0), lid=.95, ear=(.1, .1))
    d['noground'] = A(1.); return d
def walk(p, st=.42, duty=.62):
    d = P(ST);
    def ft(ph, x0, lift):
        q = (p + ph) % 1
        if q < duty: return x0 + st - 2 * st * q / duty, 0., 0.
        u = (q - duty) / (1 - duty); return x0 - st + 2 * st * ease(u), lift * math.sin(math.pi * u), math.sin(math.pi * u)
    for k, w, ph, x0 in (('hl', 'm', 0, -1.02), ('fl', 'w', .75, 1.02), ('hr', 'm', .5, -1.02), ('fr', 'w', .25, 1.02)):
        x, z, u = ft(ph, x0, .24 if w == 'w' else .20); s = 1 if k[1] == 'l' else -1; d[k] = A(x, .24 * s, z); rel = (x - x0) / st
        if w == 'w': d['w' + k[1]] = A(-.04 - .16 * u - .05 * min(0, rel), 0, .30 - .08 * u); d['p' + k[1]] = A(1, 0, -.9 * u)
        else: d['m' + k[1]] = A(-.24 - .14 * u + .06 * rel, 0, .46 - .04 * u); d['p' + k[1]] = A(1, 0, -.6 * u)
    b = .028 * S(2 * p); d['pelvis'] = d['pelvis'] + A(0, .03 * S(p), b); d['chest'] = d['chest'] + A(0, -.03 * S(p), -b); d['mid'] = d['mid'] + A(0, 0, -.02)
    d['head'] = d['head'] + A(.02 * S(2 * p + .1), 0, -.6 * b); d['hrot'] = A(-20 + 2 * S(p), 2 + 1.5 * S(2 * p), 0)
    t = d['tail'].copy()
    for i in range(5): t[i] += A(.04 * i * S(p - .1 * i) * .7, .05 * i * S(p - .12 * i), 0)
    d['tail'] = t; return d
def run(p):
    d = P(ST); st = .62; duty = .42
    for k, ph, x0 in (('hl', 0, -.85), ('hr', .93, -.85), ('fl', .48, .95), ('fr', .40, .95)):
        q = (p + ph) % 1; s = 1 if k[1] == 'l' else -1
        if q < duty: x, z, u = x0 + st - 2 * st * q / duty, 0, 0
        else: v = (q - duty) / (1 - duty); u = math.sin(math.pi * v); x, z = x0 - st + 2 * st * ease(v), .42 * u
        d[k] = A(x, .22 * s, z)
        if k[0] == 'f': d['w' + k[1]] = A(-.06 - .2 * u, 0, .28 - .14 * u); d['p' + k[1]] = A(1, 0, -.9 * u)
        else: d['m' + k[1]] = A(-.28 - .16 * u, 0, .44 - .12 * u); d['p' + k[1]] = A(1, 0, -.7 * u)
    f = S(p + .05); d['pelvis'] += A(.10 * f, 0, .10 * S(p + .55) - .08); d['chest'] += A(-.06 * f, 0, .10 * S(p + .05) - .10); d['mid'] += A(0, 0, .07 * f - .05)
    d['head'] = A(1.72 - .05 * f, 0, 2.28 + .07 * S(p)); d['hrot'] = A(-14, 2 - 4 * S(p), 0); d['ear'] = A(.35, .35)
    d['tail'] = np.array([[-1.42, 0, 1.7], [-1.95, 0, 1.85], [-2.35, 0, 1.95 + .1 * f], [-2.7, 0, 2.05 + .2 * f], [-2.95, 0, 2.2 + .3 * f]]); return d
def crouch(p):
    w = S(p); return P(pelvis=(-.85, .09 * w, 1.12), mid=(-.1, .04 * w, .92), chest=(.62, 0, .78), head=(1.25, 0, 1.28), hrot=(-14, -2, 0), fl=(1.15, .28, 0), fr=(1.05, -.28, 0), wl=(-.12, 0, .22), wr=(-.12, 0, .22),
                       hl=(-.85, .34, .05 * max(0, w)), hr=(-.85, -.34, .05 * max(0, -w)), ml=(-.35, 0, .34), mr=(-.35, 0, .34), lid=1.1, ear=(-.05, -.05),
                       tail=[[-1.3, 0, 1.25], [-1.75, .05 * w, 1.1], [-2.15, .12 * w, .8], [-2.55, .2 * w, .7], [-2.9, .3 * w, .85 + .15 * w]], body=(-28, 0, 0))
LEAP = P(pelvis=(-.95, 0, 1.45), mid=(0, 0, 1.68), chest=(.90, 0, 1.75), head=(1.55, 0, 2.45), hrot=(-14, 6, 0), fl=(1.75, .24, 1.25), fr=(1.65, -.24, 1.05), wl=(-.22, 0, .1), wr=(-.22, 0, .1), hl=(-1.75, .28, .45), hr=(-1.70, -.28, .35), ml=(.12, 0, .45), mr=(.12, 0, .45),
         tail=[[-1.4, 0, 1.55], [-1.9, 0, 1.6], [-2.3, 0, 1.75], [-2.65, 0, 2.0], [-2.85, 0, 2.3]], body=(-28, 0, 0), lid=1.1);
LAND = P(pelvis=(-.80, 0, 1.75), mid=(0, 0, 1.62), chest=(.85, 0, 1.38), head=(1.45, 0, 2.08), hrot=(-14, -6, 0), fl=(1.40, .24, .2), fr=(1.32, -.24, .1), hl=(-.75, .28, .75), hr=(-.70, -.28, .7), tail=[[-1.2, 0, 1.95], [-1.6, 0, 2.2], [-1.9, 0, 2.6], [-2.05, 0, 3.0], [-2.0, 0, 3.4]], body=(-28, 0, 0), lid=1.1)
def eat(p):
    a = S(2 * p); return P(pelvis=(-.95, 0, 1.52), mid=(0, 0, 1.36), chest=(.88, 0, 1.10), head=(1.55, 0, .98 + .035 * a), hrot=(-12, -38 + 3 * a, 0), fl=(1.0, .34, 0), fr=(.92, -.34, 0), lid=.45, mouth=.25 + .25 * a,
                           tail=[[-1.4, 0, 1.6], [-1.85, 0, 1.5], [-2.2, .05 * S(p), 1.25], [-2.5, .15 * S(p), 1.2], [-2.75, .25 * S(p), 1.4 + .1 * S(p)]], body=(-28, 0, 0))
STRETCH = P(pelvis=(-1.05, 0, 1.72), mid=(-.15, 0, 1.18), chest=(.62, 0, .74), head=(1.30, 0, 1.22), hrot=(-16, 14, 0), fl=(1.75, .30, 0), fr=(1.70, -.30, 0), wl=(-.3, 0, .06), wr=(-.3, 0, .06), lid=0., mouth=.55, ear=(.4, .4),
            tail=[[-1.45, 0, 1.95], [-1.7, 0, 2.35], [-1.75, 0, 2.85], [-1.6, 0, 3.3], [-1.3, 0, 3.55]], body=(-28, 0, 0))
def groom(p):
    a = S(p * 2); hp = -26 + 7 * a; d = sit(-30, hp, .2 * S(p), lid=-.05, head=(.60, -.05, 2.42), mouth=.18 + .12 * a); hr_ = rot(-30, hp, 0); m = A(.60, -.05, 2.42) + hr_ @ A(1.02, -.04, -.42)
    d['fr'] = m - A(0, 0, .13) + A(.02, 0, -.10 - .05 * a); d['wr'] = A(-.05, 0, -.26); d['pr'] = A(-.35, 0, .9); d['er'] = A(-.4, -.8, -.6); return d
def paw(t):
    u = ease(min(1, t * 2.4) if t < .5 else min(1, (1 - t) * 2.4)); d = sit(-38, 8 * u, 0); b = P(d); b['fr'] = A(1.18, -.42, 1.72); b['wr'] = A(-.10, 0, -.24); b['pr'] = A(.25, 0, 1); b['er'] = A(-.6, -.3, -1); b['chest'] = d['chest'] + A(-.03, .06, .02)
    r = mix(d, b, u); w = .12 * S(t * 3) * u; r['fr'] = r['fr'] + A(0, w, 0); return r
def pet(p): return sit(-36 + 5 * S(p), 17 + 3 * C(p), .5 * S(p), hrot=(-36 + 5 * S(p), 17 + 3 * C(p), 9 * S(p)), head=(.53, -.05 + .05 * S(p), 2.58), lid=0., ear=(.25, .25))
def meow(t):
    u = ease(min(1, t * 3.2)) if t < .6 else ease((1 - t) / .4); return sit(-38, 3 + 13 * u, 0, mouth=.95 * u, lid=1 - .55 * u, ear=(.15 * u, .15 * u))
def loafb(l): return loaf(lid=l)

YAWS = [-84, -62, -40, -22, -6, 10, 26]; PITCH = [-22, 3, 27]; TL = [-1, -.5, 0, .5, 1]
F_ = {}
def seq(n, k, fn):
    for i in range(k): F_['%s_%02d' % (n, i)] = (lambda i=i: fn(i, k))
seq('stand', 1, lambda i, k: ST)
seq('walk', 16, lambda i, k: walk(i / k)); seq('run', 10, lambda i, k: run(i / k))
seq('sitdown', 8, lambda i, k: mix(ST, SIT, ease((i + 1) / (k + 1))))
for p in range(3):
    for y in range(7):
        for t in range(5): F_['look_%d%d%d' % (p, y, t)] = (lambda p=p, y=y, t=t: sit(YAWS[y], PITCH[p], TL[t]))
        for b, l in enumerate((.45, -.05)): F_['blink_%d%d%d' % (p, y, b)] = (lambda p=p, y=y, l=l: sit(YAWS[y], PITCH[p], 0, lid=l))
seq('groomin', 4, lambda i, k: mix(SIT, groom(0), ease((i + 1) / (k + 1)))); seq('groom', 12, lambda i, k: groom(i / k))
seq('loafin', 7, lambda i, k: mix(SIT, LOAF, ease((i + 1) / (k + 1)))); seq('loaf', 3, lambda i, k: loafb([1, .45, -.05][i]))
seq('sleepin', 6, lambda i, k: mix(LOAF, sleep(0), ease((i + 1) / (k + 1)))); seq('sleep', 10, lambda i, k: sleep(S(i / k)))
seq('petin', 4, lambda i, k: mix(SIT, pet(0), ease((i + 1) / (k + 1)))); seq('pet', 14, lambda i, k: pet(i / k))
seq('flopin', 10, lambda i, k: mix(SIT, FLOP, ease((i + 1) / (k + 1)))); seq('flop', 14, lambda i, k: flop(S(i / k), S(i / k + .3), S(i / k + .1), lid=.62, hy=5 * S(i / k)))
seq('dangle', 8, lambda i, k: dangle(i / k)); seq('crouch', 8, lambda i, k: crouch(i / k))
seq('jump', 4, lambda i, k: [mix(crouch(0), LEAP, .55), LEAP, mix(LEAP, LAND, .5), LAND][i])
seq('eat', 8, lambda i, k: eat(i / k)); seq('stretch', 16, lambda i, k: mix(ST, STRETCH, ease(min(1, (i + 1) / 6) if i < 10 else (16 - i) / 7)))
seq('meow', 9, lambda i, k: meow((i + .5) / k)); seq('paw', 12, lambda i, k: paw((i + .5) / k))
seq('turn', 4, lambda i, k: P(ST, body=([-44, -60, -75, -88][i], 0, 0), hrot=([-22, -20, -11, -2][i], 2, 0)))
def lick(p):
    a = S(2 * p); return sit(14, -8 + 9 * a, .2 * S(p), head=(.84, -.04, 2.40 + .06 * a), lid=.02, mouth=.45 + .25 * a, chest=(.36, 0, 1.62))
def swat(t):
    u = ease(min(1, t * 3) if t < .55 else (1 - t) / .45); d = sit(-10, 2, 0); b_ = P(d); w = math.sin(math.pi * min(1, max(0, (t - .2) / .4)))
    b_['fr'] = A(1.35 + .28 * w, -.30 + .25 * w, 1.95 - .45 * w); b_['wr'] = A(-.20, 0, -.10); b_['pr'] = A(.8, 0, .5 - .9 * w); b_['er'] = A(-.6, -.3, -1); b_['chest'] = d['chest'] + A(.08, .05, 0); b_['ear'] = A(.3, .3); return mix(d, b_, u)
def bump(t):
    u = math.sin(math.pi * t) ** .7; return mix(ST, P(ST, chest=(1.02, 0, 1.55), head=(1.86, .02, 2.12), hrot=(-12, -20, 16), lid=-.05, ear=(.3, .3), pelvis=(-.94, 0, 1.62)), u)
seq('lickin', 3, lambda i, k: mix(SIT, lick(0), ease((i + 1) / (k + 1)))); seq('lick', 8, lambda i, k: lick(i / k))
seq('swat', 8, lambda i, k: swat((i + .5) / k)); seq('bump', 9, lambda i, k: bump((i + .5) / k))
if len(sys.argv) > 1 and sys.argv[1] == 'names': open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'frames', 'names.txt'), 'w').write('\n'.join(F_) + '\n'); sys.exit()

if __name__ == '__main__':
    mode, wi, wn = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); here = os.path.dirname(os.path.abspath(__file__)); names = list(F_)
    if mode == 'prev':
        cat.DENS = .7; names = sys.argv[4].split(',') if len(sys.argv) > 4 else [n for n in names if not n.startswith(('look', 'blink'))]
        if len(sys.argv) < 5: names = [n for n in names if int(n.split('_')[1]) % 3 == 1 or n.startswith(('stand', 'jump', 'loaf_'))] + ['look_000', 'look_034', 'look_062', 'look_202', 'look_222', 'look_262', 'blink_120', 'blink_121', 'look_102', 'look_162']
        out = os.path.join(here, 'prev'); cat.setup(320, 240, 24)
    else: out = os.path.join(os.path.dirname(here), 'frames'); cat.setup(400, 300, 64)
    os.makedirs(out, exist_ok=True); t = time.time(); c = 0
    for n in names[wi::wn]:
        f = os.path.join(out, n + '.png')
        if mode != 'prev' and os.path.exists(f): continue
        cat.make(F_[n]()); cat.render(f); c += 1
        if time.time() - t > 540: break
    print('done', wi, c, round(time.time() - t), flush=True)
