# Rubik AI soundtrack (forked from Nexora v2): 130 BPM EDM / Vinahouse-style remix, 10 bars (18.46 s), seamless loop.
# Every SFX lands on the frame where the matching visual happens (same times as index.html).
# Usage: python3 audio.py build/music.wav
import sys, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
BPM = 130
B = 60 / BPM                 # beat
S16 = B / 4                  # 16th note
BAR = 4 * B
DUR = 10 * BAR
N = int(round(SR * DUR))
TAIL = int(SR * 2.5)         # spill-over that gets wrapped back onto the start
NT = N + TAIL
rng = np.random.default_rng(11)

# timeline (identical to index.html)
T_LOCK = BAR + 2 * B
T_FILTER = 2 * BAR
T_PASS = 2 * BAR + 3 * B
T_BUY = 3 * BAR
T_INIT = 4 * BAR
T_HOLD = 5 * BAR
T_TAKE = 7 * BAR
T_CARD = 8 * BAR
T_LOOP = DUR - 2 * B
CHECKS = [T_FILTER + (i + .5) * B / 2 for i in range(6)]
SELLS = [T_TAKE + i * B / 2 for i in range(6)]
GAP = (T_TAKE - B / 2, T_TAKE)          # 1/8 note of silence before the drop

bus = {k: np.zeros((NT, 2)) for k in ('drums', 'music', 'sfx')}

def lp(x, f, o=2): return sosfilt(butter(o, min(f, SR / 2 - 100), 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, SR / 2 - 100)], 'band', fs=SR, output='sos'), x)
def env(n, dec): return np.exp(-np.arange(n) / SR / dec)
def noise(sec): return rng.standard_normal(int(SR * sec))
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
def in_gap(t): return GAP[0] - 1e-6 <= t < GAP[1] - 1e-6

def seq(*parts):
    n = max(int(o * SR) + len(s) for o, s in parts)
    out = np.zeros(n)
    for o, s in parts: i = int(o * SR); out[i:i + len(s)] += s
    return out

def add(name, t, sig, gain=1.0, pan=0.0):
    i = int(round(t * SR))
    if i < 0: sig, i = sig[-i:], 0
    if i >= NT: return
    sig = sig[: NT - i]
    l, r = gain * np.sqrt((1 - pan) / 2) * 1.414, gain * np.sqrt((1 + pan) / 2) * 1.414
    bus[name][i:i + len(sig), 0] += sig * l
    bus[name][i:i + len(sig), 1] += sig * r

# ---------- oscillators ----------
def tt_(n): return np.arange(n) / SR
def saw(f, sec, det=0.0):
    n = int(SR * sec); ph = (f * (1 + det) * tt_(n) + rng.random()) % 1
    return 2 * ph - 1
def square(f, sec, duty=.5):
    n = int(SR * sec); return np.where((f * tt_(n)) % 1 < duty, 1.0, -1.0)
def tone(f, sec, dec, harm=(1,), amp=1.0):
    n = int(SR * sec); t = tt_(n)
    return sum(np.sin(2 * np.pi * f * h * t) / (k + 1) for k, h in enumerate(harm)) * env(n, dec) * amp
def supersaw(freqs, sec, cutoff=5000, voices=5, spread=.012):
    out = sum(saw(f, sec, d) for f in freqs for d in np.linspace(-spread, spread, voices))
    return lp(out / (len(freqs) * voices) * 2.2, cutoff, 2)

# ---------- drums ----------
def kick(big=False):
    n = int(SR * (.6 if big else .34)); t = tt_(n)
    f = 46 + (170 if big else 140) * np.exp(-t * 32)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .26 if big else .16)
    s[:160] += np.linspace(.9, 0, 160) * hp(rng.standard_normal(160), 2000)
    return np.tanh(s * 2.2) * .95
def clap():
    n = int(SR * .26); e = env(n, .08)
    for d in (0, .009, .018): j = int(d * SR); e[j:j + 60] += .8
    return bp(rng.standard_normal(n), 1000, 5200) * e * .7
def snare():
    n = int(SR * .18)
    return (bp(rng.standard_normal(n), 1500, 7000) * env(n, .06) + tone(190, .18, .05) * .6) * .7
def hat(open_=False):
    n = int(SR * (.2 if open_ else .05)); return hp(rng.standard_normal(n), 8000, 4) * env(n, .07 if open_ else .014)
def crash():
    n = int(SR * 1.8); return hp(rng.standard_normal(n), 5000) * env(n, .55) * .5

# ---------- harmony ----------
# bar:     0     1     2    3     4    5    6    7     8    9  -> loops to 0
CHORDS = ['Am', 'Am', 'F', 'Am', 'C', 'F', 'G', 'Am', 'F', 'G']
ROOT = {'Am': 45, 'F': 41, 'C': 48, 'G': 43}                       # bass MIDI notes
TRIAD = {'Am': [57, 60, 64], 'F': [53, 57, 60], 'C': [55, 60, 64], 'G': [55, 59, 62]}

def bass_note(m, sec, accent=1.0):
    f = mtof(m); n = int(SR * sec)
    s = saw(f, sec) * .6 + saw(f, sec, .004) * .4 + np.sin(2 * np.pi * f / 2 * tt_(n)) * .5
    cut = 300 + 2400 * accent * env(n, .045)
    out = np.zeros(n); h = n // 8                                    # stepped filter envelope
    for j in range(8): out[j * h:(j + 1) * h] = lp(s[j * h:(j + 1) * h], cut[j * h], 2)
    a = np.minimum(1, tt_(n) / .004) * np.minimum(1, (sec - tt_(n)) / .012)
    return np.tanh(out * 2.4) * a * .55
def stab(chord, sec=.16, cutoff=6000):
    n = int(SR * sec)
    return supersaw([mtof(m + 12) for m in TRIAD[chord]], sec, cutoff) * env(n, sec * .45)
def pluck(m, sec=.22, cutoff=7000):
    n = int(SR * sec)
    return lp(saw(mtof(m), sec) * .5 + square(mtof(m) * 2, sec, .3) * .25, cutoff) * env(n, .07)
def pad(chord, sec):
    n = int(SR * sec); a = np.minimum(1, tt_(n) / .25) * np.minimum(1, (sec - tt_(n)) / .3)
    return supersaw([mtof(m) for m in TRIAD[chord]] + [mtof(TRIAD[chord][0] - 12)], sec, 2200, 4, .008) * a * .45

# ---------- arrangement ----------
LEAD = [(0, 0), (3, 3), (6, 7), (8, 5), (10, 3), (12, 0), (14, -2)]  # 16th step, semitones above A5 (minor pentatonic)
kicks = []
for bar in range(10):
    t0 = bar * BAR; ch = CHORDS[bar]
    build = bar in (5, 6); drop = bar in (3, 4, 7, 8, 9)
    # kick: four on the floor; bar 6 doubles to 8ths in the 2nd half, then the gap
    for b in range(4):
        tk = t0 + b * B
        if not in_gap(tk): add('drums', tk, kick(abs(tk - T_BUY) < 1e-6 or abs(tk - T_TAKE) < 1e-6 or abs(tk - T_CARD) < 1e-6), 1.0); kicks.append(tk)
        if bar == 6 and b >= 2 and not in_gap(tk + B / 2): add('drums', tk + B / 2, kick(), .8); kicks.append(tk + B / 2)
    # claps on 2 & 4
    if not build:
        for b in (1, 3): add('drums', t0 + b * B, clap(), .85, .05)
    # hats: 16ths with accents, open hat on the offbeat
    for s in range(16):
        th = t0 + s * S16
        if in_gap(th): continue
        if s % 4 == 2: add('drums', th, hat(True), .32, .2)
        elif not build or s % 2 == 0: add('drums', th, hat(), .22 if s % 2 else .12, -.25)
    # rolling offbeat bass ("giat"): 16ths 2,3,4 of every beat, accent on the offbeat
    for b in range(4):
        for s, acc in ((1, .45), (2, 1.0), (3, .6)):
            tb = t0 + b * B + s * S16
            if in_gap(tb) or (bar == 6 and b >= 2 and s != 2): continue
            add('music', tb, bass_note(ROOT[ch] + (12 if s == 3 and b % 2 else 0), S16 * .92, acc), 1.0)
    # pad bed
    add('music', t0, pad(ch, BAR + .25), .5 if not build else .65)
    # offbeat supersaw stabs on the drop bars
    if drop:
        for b in range(4): add('music', t0 + b * B + B / 2, stab(ch), .55, .25 if b % 2 else -.25)
    # lead hook on drop bars
    if drop:
        for step, semi in LEAD:
            add('music', t0 + step * S16, pluck(81 + semi), .42, .1)
    # scanner arp: 16th chord tones over two octaves (scan + filter + card)
    if bar in (0, 1, 2, 8, 9):
        tones = TRIAD[ch] + [m + 12 for m in TRIAD[ch]]
        order = [0, 1, 2, 3, 4, 5, 4, 3, 1, 2, 3, 4, 5, 4, 2, 1]
        for s in range(16):
            cut = 1800 + 4500 * ((bar * 16 + s) / 31) if bar < 2 else 6000
            add('music', t0 + s * S16, pluck(tones[order[s]] + 12, .14, cut), .2, .35 if s % 2 else -.35)

# build: snare roll 8ths -> 16ths -> 32nds, white-noise riser, pitch riser
t = T_HOLD
while t < GAP[0] - 1e-6:
    rel = (t - T_HOLD) / (GAP[0] - T_HOLD)
    add('drums', t, snare(), .25 + .6 * rel)
    t += B / 2 if rel < .5 else B / 4 if rel < .8 else B / 8
def riser(sec, f0=300, f1=9000):
    n = int(SR * sec); out = np.zeros(n); k = 24; seg = n // k
    for j in range(k):
        f = f0 * (f1 / f0) ** (j / k)
        out[j * seg:(j + 1) * seg] = bp(rng.standard_normal(seg), f, f * 1.8)
    return out * np.linspace(.1, 1, n) ** 2
add('sfx', T_HOLD, riser(GAP[0] - T_HOLD), .5)
n = int(SR * (GAP[0] - T_HOLD)); f = 200 * 2 ** (tt_(n) / (GAP[0] - T_HOLD) * 3)
add('sfx', T_HOLD, lp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 5000) * np.linspace(0, .12, n), 1.0)

# ---------- sound effects ----------
def sfx_glitch(chord='Am', reps=6):          # stuttered stab chop
    piece = stab(chord, .06, 8000)
    return seq(*[(i * S16 / 2, piece * (1 - i / (reps + 2))) for i in range(reps)])
def sfx_whoosh(sec=.45, up=True):
    n = int(SR * sec); out = np.zeros(n); k = 12; seg = n // k
    for j in range(k):
        f = 500 * 2 ** ((j if up else k - 1 - j) * .45)
        out[j * seg:(j + 1) * seg] = bp(rng.standard_normal(seg), f, f * 2.2)
    return out * np.sin(np.pi * np.arange(n) / n) ** 2 * .6
def sfx_laser(f0=2400, f1=180, sec=.28):
    n = int(SR * sec); f = f0 * (f1 / f0) ** (tt_(n) / sec)
    ph = np.cumsum(f) / SR
    return lp(np.sin(2 * np.pi * ph) + .4 * np.sign(np.sin(2 * np.pi * ph * 2)), 9000) * env(n, sec / 2.5) * .35
def sfx_lock():
    return seq((0, sfx_laser(3000, 300, .22)), (0, kick(True) * .6), (.05, tone(1318.5, .4, .12, (1, 2), .4)), (.12, tone(1975.5, .45, .16, (1, 2), .4)))
def sfx_tick(i):
    return seq((0, tone(1567.98 * 2 ** (i * 2 / 12), .12, .035, (1, 3), .5)), (0, hp(noise(.012), 5000) * .3))
def sfx_stamp():
    n = int(SR * .5)
    return seq((0, kick(True) * .9), (0, lp(noise(.5), 900) * env(n, .07) * .8),
               (.02, tone(1046.5, .6, .25, (1, 2), .3)), (.08, tone(1318.5, .6, .25, (1, 2), .28)), (.14, tone(1568, .7, .3, (1, 2), .3)))
def sfx_impact():
    n = int(SR * 1.6); m = int(SR * 1.1)
    sub = np.sin(2 * np.pi * np.cumsum(65 * np.exp(-tt_(m) * 1.8)) / SR) * env(m, .45) * .8
    return seq((0, kick(True) * 1.1), (0, hp(rng.standard_normal(n), 2500) * env(n, .45) * .4), (0, sub))
def sfx_coin(f=2349.3):
    return seq((0, tone(f, .3, .07, (1, 2.01), .45)), (.04, tone(f * 4 / 3, .35, .09, (1,), .35)), (0, hp(noise(.008), 6000) * .3))
def sfx_kaching():
    return seq((0, hp(noise(.03), 3000) * .5), (.03, tone(2637, .8, .3, (1, 2.4), .4)), (.03, tone(3136, .8, .3, (1, 2.4), .35)),
               *[(.1 + i * .06, tone(f, .7, .28, (1, 2), .22)) for i, f in enumerate([1318.5, 1760, 2217.5, 2637, 3520])])
def sfx_count(sec):                          # number count-up ticker
    parts = []; t = 0
    while t < sec:
        parts.append((t, tone(1800 + 1400 * t / sec, .03, .008, (1,), .25)))
        t += .06 - .035 * (t / sec)
    return seq(*parts)
def sfx_chatter(sec):                         # digital decode chatter
    parts = []; t = 0
    while t < sec:
        parts.append((t, tone(2000 + rng.random() * 3500, .02, .006, (1,), .12 + rng.random() * .1))); t += S16 / 2
    return seq(*parts)
def reverse_cymbal(sec):
    c = crash()[: int(SR * sec)]; return c[::-1] * np.linspace(0, 1, len(c)) ** 1.5 * 1.4

# scan hook
add('sfx', 0, sfx_glitch('Am', 8), .5)
add('sfx', 0, crash(), .55)
add('sfx', .2, sfx_chatter(T_LOCK + .5 - .2), .6, .3)
for k in range(1, 6): add('sfx', k * B * 1.5, tone(1760, .2, .05, (1, 2), .18), 1.0, -.4 if k % 2 else .4)   # radar pings
add('sfx', T_LOCK, sfx_lock(), .9)
add('sfx', T_FILTER - .35, sfx_whoosh(.4), .55, -.3)
for i, t in enumerate(CHECKS): add('sfx', t, sfx_tick(i), .8, -.2 + i * .08)
add('sfx', T_PASS, sfx_stamp(), .85)
add('sfx', T_BUY - .4, sfx_whoosh(.42), .6, .3)
add('sfx', T_BUY, sfx_impact(), 1.0)
add('sfx', T_BUY, sfx_laser(400, 3000, .3), .5)
add('sfx', T_BUY, sfx_coin(1760), .8)
add('sfx', T_BUY, crash(), .5)
add('sfx', T_INIT, sfx_coin(2349.3), .9, .2)
add('sfx', T_INIT, sfx_glitch('C', 4), .4)
add('sfx', T_TAKE, sfx_impact(), 1.1)
add('sfx', T_TAKE, crash(), .7)
for i, t in enumerate(SELLS): add('sfx', t, sfx_coin(2349.3 * 2 ** (i * 2 / 12)), .85, -.4 + i * .16)
add('sfx', SELLS[-1] + B / 2, sfx_glitch('Am', 6), .45)
add('sfx', T_CARD - .35, sfx_whoosh(.38, False), .5)
add('sfx', T_CARD, sfx_impact(), .9)
add('sfx', T_CARD, sfx_kaching(), .8)
add('sfx', T_CARD + .2, sfx_count(1.2), .8, .1)
for i in range(6): add('sfx', T_CARD + .45 + i * .1, tone(1200 + i * 120, .08, .02, (1, 2), .25), 1.0, -.3 + i * .12)
add('sfx', T_LOOP - .05, sfx_whoosh(.4), .55, .3)
add('sfx', DUR - .9, reverse_cymbal(.9), .7)      # leads into the downbeat at t=0 (wrapped loop)

# ---------- vocal chops: formant synthesis, no samples ----------
VOWELS = {'a': [(800, 1.0, 90), (1150, .5, 100), (2900, .25, 140)],
          'o': [(450, 1.0, 70), (800, .45, 90), (2830, .15, 120)],
          'e': [(420, 1.0, 70), (2000, .55, 110), (2600, .3, 140)],
          'i': [(300, 1.0, 60), (2300, .5, 110), (3000, .3, 140)]}
def voice(f0, sec, v1, v2=None, glide=1.0, breath=.06, vib=.012):
    n = int(SR * sec); t = tt_(n)
    f = f0 * glide ** (t / sec) * (1 + vib * np.sin(2 * np.pi * 5.5 * t))
    ph = np.cumsum(f) / SR
    src = lp(2 * (ph % 1) - 1, 5000) + breath * rng.standard_normal(n)
    filt = lambda v: sum(bp(src, F - bw, F + bw) * g for F, g, bw in VOWELS[v])
    out = filt(v1)
    if v2:
        w = np.clip(t / sec * 1.6 - .25, 0, 1); out = out * (1 - w) + filt(v2) * w
    a = np.minimum(1, t / .008) * np.minimum(1, (sec - t) / (sec * .35))
    return out * a / (np.max(np.abs(out)) + 1e-9)
def hey(f0=260, sec=.28, stack=3):
    h = bp(noise(.045), 900, 3200) * np.linspace(0, 1, int(SR * .045)) ** .5 * .35
    parts = []
    for j in range(stack):
        d = (1 + (j - 1) * .012); off = .03 + j * .011
        parts.append((off, np.tanh(voice(f0 * d, sec, 'e', 'i', .85, .1) * 1.6) * .8))
    return seq((0, h), *parts) / stack * 1.6
def chop(m, sec, v):
    return voice(mtof(m), sec, v, None, 1.0, .03, .006)

add('sfx', T_TAKE - B, hey(270, .3, 4), .75)                   # big "HEY!" right before the gap and the drop
for bar in (7, 8):
    for b in (1, 3): add('sfx', bar * BAR + b * B, hey(240, .22, 3), .32, -.2 if b == 1 else .2)
for bar in (3, 4, 7, 8, 9):                                     # offbeat vocal chop riff ("ah-oh") on the drop bars
    for j, (step, semi) in enumerate([(2, 0), (6, 3), (10, 7), (14, 5)]):
        add('music', bar * BAR + step * S16, chop(69 + semi, S16 * 1.7, 'a' if j % 2 == 0 else 'o'), .3, .15 if j % 2 else -.15)

# ---------- mix: sidechain pump, master, loop wrap ----------
sc = np.ones(NT)
for tk in kicks:
    i = int(tk * SR); m = min(NT - i, int(SR * .3))
    sc[i:i + m] = np.minimum(sc[i:i + m], 1 - .72 * np.exp(-np.arange(m) / SR / .075))
i0, i1 = int(GAP[0] * SR), int(GAP[1] * SR)
gate = np.ones(NT); gate[i0:i1] = 0
fade = int(.006 * SR); gate[i0:i0 + fade] = np.linspace(1, 0, fade); gate[i1 - fade:i1] = np.linspace(0, 1, fade)
music = bus['music'] * sc[:, None] * gate[:, None]
drums = bus['drums'] * gate[:, None]
mix = drums * .95 + music * .8 + bus['sfx'] * .9
mix[:, 0] = hp(mix[:, 0], 28); mix[:, 1] = hp(mix[:, 1], 28)
mix[:TAIL] += mix[N:N + TAIL]                  # wrap the tail so the end flows into the start
mix = mix[:N]
print('pre-master peak', round(float(np.abs(mix).max()), 2), 'p99.5', round(float(np.percentile(np.abs(mix), 99.5)), 2))
mix *= 1.1 / np.percentile(np.abs(mix), 99.5)    # soft-clip only the top transients
mix = np.tanh(mix)
mix *= 10 ** (-1 / 20) / np.max(np.abs(mix))

out = sys.argv[1] if len(sys.argv) > 1 else 'build/music.wav'
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', out, f'{N / SR:.3f}s', 'kicks', len(kicks))
