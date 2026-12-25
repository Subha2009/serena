"""Simple instrumental guide track (plucks, bells, claps) so the preview has a beat before the real song exists."""
import os, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lipsync

R = 44100
song = lipsync.Song(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data'))
N = int((song.last / 24 + .5) * R)
out = np.zeros(N)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
rng = np.random.default_rng(1)


def add(t, x, g):
    i = int(t * R)
    x = x[:max(0, N - i)]
    out[i:i + len(x)] += g * x


def bell(m, d=.7):
    t = np.arange(int(d * R)) / R
    return (np.sin(2 * np.pi * hz(m) * t) + .35 * np.sin(2 * np.pi * hz(m) * 3.01 * t) * np.exp(-t * 14)) * np.exp(-t * 6)


def pluck(m, d=.5):
    t = np.arange(int(d * R)) / R
    return sum(np.sin(2 * np.pi * hz(m) * k * t) / k ** 1.4 * np.exp(-t * (5 + 3 * k)) for k in range(1, 7))


def clap():
    x = rng.normal(size=int(.09 * R))
    return np.diff(x, prepend=0) * np.exp(-np.arange(len(x)) / R * 55)


CH = [(60, 64, 67), (65, 69, 72), (67, 71, 74), (60, 64, 67)]
MEL = [[0, 0, 1, 1, 2, 2, 1], [2, 2, 1, 1, 0, 1, 2], [0, 1, 2, 2, 1, 1, 0], [2, 1, 2, 1, 0, 0, 0]]
for b in range(30):
    c, T = CH[b % 4], lambda q: song.seconds(b * 48 + q) - song.offset
    for q in (0, 24):
        add(T(q), pluck(c[0] - 24, .7), .30)
    for q in (12, 36, 42):
        for k, m in enumerate(c):
            add(T(q) + k * .008, pluck(m), .10)
    for i, s in enumerate([s for s in song.syll if s[2] == b]):
        add(song.seconds(s[0]) - song.offset, bell(c[MEL[b % 4][i % 7]] + 12), .16)
        if s[3] == 'clap':
            add(song.seconds(s[0]) - song.offset, clap(), .5)
    if song.lines[b]['singer'] == 'all':
        for q in (12, 36):
            add(T(q), clap(), .22)
out /= np.abs(out).max() * 1.15
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
    w.writeframes((out * 32767).astype('<i2').tobytes())
