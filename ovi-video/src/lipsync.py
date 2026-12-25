"""Lyrics -> mouth shapes. Uses real word times from data/song.json when present, else an even beat grid."""
import json, os, re
import numpy as np

FPS = 24
# word -> syllables; each syllable = (mouth before the vowel, vowel, mouth after)
W = {
 'beep': ['M E M'], 'oh': ['- O U'], 'hello': ['- E L', 'L O U'], 'i': ['- A E'], 'am': ['- A M'], 'ovi': ['- O F', 'F E -'],
 'here': ['- E L'], 'we': ['U E -'], 'go': ['L O U'], 'blue': ['M U -'], 'car': ['L A -'], 'one': ['U A L'], 'big': ['M E L'],
 'wake': ['U E L'], 'up': ['- A M'], 'no': ['L O U'], 'more': ['M O -'], 'sleep': ['L E M'], 'hands': ['- A L'], 'and': ['- A L'],
 'clap': ['L A M'], 'time': ['L A M'], 'to': ['L U -'], 'play': ['M E -'], 'now': ['L A U'], 'nap': ['L A M'], 'fast': ['F A L'],
 'then': ['L E L'], 'slow': ['L O U'], 'hey': ['- E -'], 'everybody': ['- E F', 'L E -', 'M A L', 'L E -'], 'quack': ['U A L'],
 'yellow': ['E E L', 'L O U'], 'duck': ['L A L'], 'yoo': ['E U -'], 'hoo': ['- U -'], 'may': ['M E -'], 'please': ['M E L'],
 'come': ['L A M'], 'with': ['U E L'], 'you': ['E U -'], 'two': ['L U -'], 'feet': ['F E L'], 'jump': ['U A M'], 'on': ['- O L'],
 'our': ['- A U'], 'bottoms': ['M A L', 'L U M'], 'bump': ['M A M'], 'boing': ['M O E'], 'bunny': ['M A L', 'L E -'], 'soft': ['L O F'],
 'white': ['U A L'], 'sun': ['L A L'], 'is': ['- E L'], 'shining': ['U A L', 'L E L'], 'bright': ['M A L'], 'three': ['L E -'],
 'times': ['L A M'], 'round': ['U A U'], 'spin': ['M E L'], 'smile': ['M A L'], 'grin': ['L E L'], 'me': ['M E -'], 'wave': ['U E F'],
 'your': ['E O -'], 'bye': ['M A E'],
}
VMAP = {'F': 'M', '-': None}


def words_of(text):
    return re.findall(r"[a-z]+", text.lower())


class Song:
    """Maps the 30-bar plan onto real time. nominal unit = frames at 120 BPM (48 per bar), zero based."""

    def __init__(self, data):
        self.lines = json.load(open(os.path.join(data, 'lyrics.json')))['lines']
        p = os.path.join(data, 'song.json')
        s = json.load(open(p)) if os.path.exists(p) else {}
        self.bars = np.array(s.get('bars') or np.arange(31) * 2.0, float)      # start time of each bar + end (s)
        self.offset = float(self.bars[0])
        real = s.get('words')                                                  # [[bar, word index, start, end], ...]
        real = {(int(b), int(i)): (a, e) for b, i, a, e in real} if real else {}
        self.syll = []        # (n0, n1, bar, word, [pre, vowel, post])
        for b, l in enumerate(self.lines):
            ws = words_of(l['text'])
            miss = [w for w in ws if w not in W]
            assert not miss, miss
            cnt = sum(len(W[w]) for w in ws)
            k = 0
            for i, w in enumerate(ws):
                n = len(W[w])
                for j, sy in enumerate(W[w]):
                    a = 6 * k if cnt <= 8 else 42 * k / cnt
                    z = a + (6 if k < cnt - 1 else 9)
                    if cnt == 6:
                        a = [0, 6, 12, 24, 30, 36][k]
                        z = a + (6 if k % 3 < 2 else 10)
                    a, z = a + 48 * b, z + 48 * b
                    if (b, i) in real:
                        t0, t1 = real[(b, i)]
                        d = (t1 - t0) / n
                        a, z = self.nominal(t0 + d * j), self.nominal(t0 + d * (j + 1))
                    self.syll.append((a, z, b, w, sy.split()))
                    k += 1

    def nominal(self, t):
        return float(np.interp(t, self.bars, np.arange(31) * 48.0))

    def seconds(self, n):
        return float(np.interp(n, np.arange(31) * 48.0, self.bars))

    def frame(self, n):
        """nominal (0-based) -> actual frame number (1-based)."""
        return int(round((self.seconds(n) - self.offset) * FPS)) + 1

    def nom_of_frame(self, f):
        return self.nominal((f - 1) / FPS + self.offset)

    @property
    def last(self):
        return int(round((self.bars[-1] - self.offset) * FPS))

    def hits(self, word, a=0, z=1440):
        # chosen by bar, so a word sung slightly early or late still triggers its action
        b0, b1 = int((a + 6) // 48), int(np.ceil((z - 6) / 48))
        t = sorted(min(max(s[0], a + 1), z - 4) for s in self.syll if s[3] == word and b0 <= s[2] < b1)
        for i in range(1, len(t)):
            t[i] = max(t[i], t[i - 1] + 3)
        return t

    def singers(self, n):
        return self.lines[min(max(int(n // 48), 0), 29)]['singer']

    def curves(self, who, frames, idle='smile', idle_amt=.55):
        """Per-frame weights of every mouth shape for one character."""
        ks = ('smile', 'A', 'E', 'O', 'U', 'M', 'L')
        ev = [(-99., {idle: idle_amt})]
        for a, z, b, w, (p, v, q) in self.syll:
            s = self.lines[b]['singer']
            if not (s == who or s == 'all'):
                continue
            if ev[-1][0] < a - 7:
                ev.append((a - 5, {idle: idle_amt}))
            p, q = VMAP.get(p, p), VMAP.get(q, q)
            d = z - a
            if p:
                ev.append((a - 1.2, {p: 1. if p == 'M' else .75}))
            ev.append((a + min(1.6, d * .3), {v: 1.}))
            ev.append((a + d * .58, {v: .85}))
            if q:
                ev.append((z - 1.4, {q: .9 if q == 'M' else .6}))
            else:
                ev.append((z - .8, {v: .45}))
            ev.append((z + 5, {idle: idle_amt}))
        ev.sort(key=lambda e: e[0])
        # drop "rest" events that fall inside the next syllable
        keep = [e for i, e in enumerate(ev) if not (idle in e[1] and i + 1 < len(ev) and ev[i + 1][0] < e[0] + 1 and i)]
        T = np.array([e[0] for e in keep])
        n = np.array([self.nom_of_frame(f) for f in frames])
        out = {}
        for k in ks:
            out[k] = np.interp(n, T, [e[1].get(k, 0.) for e in keep])
        return out
