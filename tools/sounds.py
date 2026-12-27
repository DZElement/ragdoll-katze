"""Echte Aufnahmen dekodieren, schneiden, als WAV ablegen."""
import sys, os, wave
import numpy as np, bpy, aud
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True); SR = 32000
def load(f):
    s = aud.Sound(os.path.join(src, f)); r = s.specs[0]; x = np.asarray(s.data(), float).mean(1); n = int(len(x) * SR / r); return np.interp(np.arange(n) * r / SR, np.arange(len(x)), x)
def save(n, x):
    w = wave.open(os.path.join(out, n + '.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
def hp(x, lo):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(F / (1 + (lo / np.maximum(f, 1)) ** 6), len(x))
x = hp(load('meows.ogg'), 180); h = SR // 50; e = np.sqrt([np.mean(x[i:i + h] ** 2) for i in range(0, len(x) - h, h)]); th = max(np.median(e) * 3, e.max() * .06); on = e > th; seg = []; i = 0
while i < len(on):
    if on[i]:
        j = i
        while j < len(on) and on[j:j + 8].any(): j += 1
        if j - i >= 10: seg.append((max(0, i - 3), min(len(on), j + 5)))
        i = j
    i += 1
print('Dauer', round(len(x) / SR, 2), 'Schwelle', round(th, 4), 'Miaus', [(round(a / 50, 2), round((b - a) / 50, 2), round(float(e[a:b].max()), 3)) for a, b in seg])
best = sorted(seg, key=lambda s: -e[s[0]:s[1]].max())[:3]
for k, (a, b) in enumerate(sorted(best)):
    y = x[a * h:b * h][:int(1.8 * SR)].copy(); m = int(.02 * SR); y[:m] *= np.linspace(0, 1, m); q = int(.08 * SR); y[-q:] *= np.linspace(1, 0, q); y *= .34 / np.abs(y).max()
    save('meow%d' % (k + 1), y); r = 1.13; save('meow%db' % (k + 1), np.interp(np.arange(int(len(y) / r)) * r, np.arange(len(y)), y))
rest = [q for q in seg if q not in best]; a, b_ = min(rest, key=lambda q: q[1] - q[0]); y = x[a * h:b_ * h].copy(); m = int(.02 * SR); y[:m] *= np.linspace(0, 1, m); q = int(.08 * SR); y[-q:] *= np.linspace(1, 0, q); y *= .20 / np.abs(y).max()
save('chirp', y); r = 1.13; save('chirpb', np.interp(np.arange(int(len(y) / r)) * r, np.arange(len(y)), y)); print('kurzer Laut', round(len(y) / SR, 2), 's')
y = hp(load('purr.ogg'), 25); y = y[int(.4 * SR):-int(.4 * SR)]; c = int(.6 * SR); t = np.linspace(0, np.pi / 2, c); body = y[:-c].copy(); body[:c] = body[:c] * np.sin(t) + y[-c:] * np.cos(t); body *= .30 / np.percentile(np.abs(body), 99.8); save('purr', body); print('Schnurren', round(len(body) / SR, 2), 's')
