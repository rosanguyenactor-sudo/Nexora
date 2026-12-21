#!/usr/bin/env python3
"""130 BPM bed + effects placed on build/events.json. Original synthesis. -> build/music.wav"""
import json, os, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
os.chdir(os.path.dirname(os.path.abspath(__file__)))
E = json.load(open('build/events.json')); SR = 44100; BT = 60 / 130; n = int(E['dur'] * SR); rg = np.random.default_rng(3)
mix = np.zeros(n + SR * 2); duck = np.ones(n + SR * 2)
T = lambda d: np.arange(int(d * SR)) / SR
def add(t, s, g=1.):
    i = int(t * SR)
    if i < n: mix[i:i + len(s)] += s[:len(mix) - i] * g
def filt(s, f, k): return sosfilt(butter(2, f, k, fs=SR, output='sos'), s)
def tone(f, d, a=.01, dec=6, h=((1, 1.), (2, .3))): t = T(d); return sum(g * np.sin(2 * np.pi * f * m * t) for m, g in h) * np.minimum(t / a, 1) * np.exp(-dec * t)
def saw(f, d): t = T(d); return sum(2 * ((f * q * t) % 1) - 1 for q in (.996, 1, 1.004)) / 3
def kick(): t = T(.32); return np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-t * 32)))) * np.exp(-t * 11)
def noise(d, f, k, dec): return filt(rg.standard_normal(int(d * SR)), f, k) * np.exp(-T(d) * dec)
CH = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]; hz = lambda m: 440 * 2 ** ((m - 69) / 12)
beats = int(E['dur'] / BT)
for b in range(beats):
    t = b * BT; ch = CH[b // 4 % 4]
    if b >= 2: add(t, kick(), .9); i = int(t * SR); duck[i:i + 9000] = np.minimum(duck[i:i + 9000], np.linspace(.35, 1, 9000))
    if b % 2 and b >= 4: add(t, noise(.16, [1200, 7000], 'band', 26), .5)
    for h in (0, .5): add(t + h * BT, noise(.05, 7500, 'high', 70), .16 if h else .1)
pad = np.zeros_like(mix)
for b in range(0, beats, 4):
    d = 4 * BT; t = T(d); s = sum(filt(saw(hz(m), d), 1500, 'low') for m in CH[b // 4 % 4]) * np.minimum(t / .05, 1) * np.minimum((d - t) / .05, 1); i = int(b * BT * SR); pad[i:i + len(s)] += s * .09
for b in range(beats * 4):
    t = b * BT / 4; ch = CH[b // 16 % 4]; i = int(t * SR)
    s = tone(hz(ch[b * 5 % 3] + 12 * (1 + b % 2)), .16, .004, 22) * .11; pad[i:i + len(s)] += s
    if b % 4 in (2, 3): s = filt(saw(hz(ch[0] - 24), BT / 4), 320, 'low') * .4 * np.minimum((BT / 4 - T(BT / 4)) / .01, 1); pad[i:i + len(s)] += s
mix += pad * duck
def whoosh(d=.3): t = T(d); return filt(rg.standard_normal(len(t)), [600, 5000], 'band') * np.sin(np.pi * t / d) ** 2
for i in (1, 3, 5): add(i * BT, whoosh(), .3); add((i + .85) * BT, noise(.05, 2500, 'high', 60), .6)
for q in E['trades']:
    add(q['start'], whoosh(.28), .28); add(q['buy'], tone(880, .14, .003, 20), .3); add(q['buy'] + .07, tone(1318, .18, .003, 16), .3)
    if q['win']:
        for j, m in enumerate((76, 80, 83, 88)): add(q['sell'] + j * .055, tone(hz(m), .4, .003, 9), .3)
        add(q['sell'], noise(.5, 5000, 'high', 8), .16)
    else:
        t = T(.4); add(q['sell'], np.sin(2 * np.pi * (260 * t - 200 * t * t)) * np.exp(-6 * t), .5); add(q['sell'], noise(.2, 500, 'low', 14), .7)
add(E['end'], noise(1.6, 4000, 'high', 3), .3); add(E['end'], tone(55, 1., .005, 4), .8)
for j, m in enumerate((69, 73, 76, 81, 85, 88)): add(E['end'] + .1 + j * .08, tone(hz(m), .8, .003, 5), .28)
mix = mix[:n]; mix = np.tanh(mix / np.percentile(np.abs(mix), 99.5) * 1.05); mix *= .89 / np.abs(mix).max(); f = int(.6 * SR); mix[-f:] *= np.linspace(1, 0, f)
wavfile.write('build/music.wav', SR, (np.stack([mix, mix], 1) * 32767).astype(np.int16)); print('music', round(E['dur'], 2), 's')
