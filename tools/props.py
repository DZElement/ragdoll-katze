import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cat
from cat import A, tube, mesh, nrm, full
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'frames'); os.makedirs(out, exist_ok=True)
def grid(fn, nu, nv, col, mat='skin'):
    U, V = np.meshgrid(np.arange(nu) / nu * 2 * np.pi, np.linspace(0, 1, nv), indexing='ij'); v = fn(U.ravel(), V.ravel()); i = np.arange(nu * nv).reshape(nu, nv); j = np.roll(i, -1, 0)
    c = col(U.ravel(), V.ravel()) if callable(col) else full(col, len(v)); mesh(v, np.stack([i[:, :-1], j[:, :-1], j[:, 1:], i[:, 1:]], -1).reshape(-1, 4), c, mat)
def ball(c, r, col, mat='skin'):
    c = np.asarray(c, float); r = np.broadcast_to(r, 3); grid(lambda u, v: c + np.stack([r[0] * np.sin(v * np.pi) * np.cos(u), r[1] * np.sin(v * np.pi) * np.sin(u), -r[2] * np.cos(v * np.pi)], 1), 40, 24, col, mat)
# Wollknaeuel (dreht sich in der App)
cat.setup(160, 160, 96, scale=1.12, cz=0.); cat.clear(); rng = np.random.default_rng(4); ball((0, 0, 0), .44, A(.45, .06, .10))
for g in range(9):
    n = nrm(rng.normal(size=3)); a = nrm(np.cross(n, A(.2, .9, .3))); b = np.cross(n, a)
    for k in range(-3, 4):
        h = k * .055; r = math.sqrt(.47 ** 2 - h * h); t = np.linspace(0, 2 * np.pi, 60); R = .92 + .09 * g / 9
        tube(n * h * R + r * R * (np.outer(np.cos(t), a) + np.outer(np.sin(t), b)), .027, A(.70, .07, .13) * rng.uniform(.8, 1.1), 'skin', 6)
cat.render(os.path.join(out, 'ball.png'))
# Napf
cat.setup(200, 100, 96, scale=1.7, cz=.36); cat.clear()
prof = np.array([[.0, .0], [.60, .0], [.66, .05], [.56, .34], [.53, .37], [.49, .34], [.45, .22], [.0, .20]]); s = np.linspace(0, 1, len(prof))
grid(lambda u, v: np.stack([np.interp(v, s, prof[:, 0]) * np.cos(u), np.interp(v, s, prof[:, 0]) * np.sin(u), np.interp(v, s, prof[:, 1])], 1), 64, 60, A(.16, .42, .72), 'nose')
for i in range(130):
    a, r = rng.random() * 6.28, .44 * math.sqrt(rng.random()); ball((r * math.cos(a), r * math.sin(a), .30 + .13 * (1 - (r / .44) ** 2) + rng.random() * .03), rng.uniform(.045, .06), A(.42, .20, .08) * rng.uniform(.7, 1.3))
cat.render(os.path.join(out, 'bowl.png'))
# Leckerli-Fisch
cat.setup(120, 80, 96, scale=1.2, cz=0.); cat.clear(); c = A(.82, .42, .16)
ball((.08, 0, 0), (.36, .12, .20), c); mesh(np.array([[-.2, -.06, 0], [-.52, -.05, .21], [-.44, -.05, 0], [-.52, -.05, -.21], [-.2, .06, 0], [-.52, .05, .21], [-.44, .05, 0], [-.52, .05, -.21]]), np.array([[0, 2, 1, 1], [0, 3, 2, 2]])[:, :3], full(c, 8), 'skin', False)
ball((.28, -.09, .06), .035, A(.03, .02, .02), 'nose'); tube([[.16, -.12, .13], [.12, -.135, 0], [.16, -.12, -.13]], .012, A(.45, .2, .07), 'skin')
cat.render(os.path.join(out, 'fish.png'))
