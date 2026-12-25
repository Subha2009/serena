"""Find when every lyric line is really sung and write data/song.json.

python align.py song.mp3            (needs faster-whisper)
"""
import json, os, re, sys, difflib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lipsync

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
SAME = {'ohvee': 'ovi', 'obie': 'ovi', 'ovie': 'ovi', 'opie': 'ovi', 'toby': 'ovi', 'beat': 'beep', 'beeb': 'beep', 'yoohoo': 'yoo', 'you': 'yoo',
        '1': 'one', '2': 'two', '3': 'three', 'too': 'two', 'to': 'two', 'by': 'bye', 'goodbye': 'bye', 'hay': 'hey', 'quick': 'quack', 'boeing': 'boing',
        'bouncing': 'boing', 'oh': 'oh', 'o': 'oh', 'whoa': 'oh', 'claps': 'clap', 'jumped': 'jump', 'plays': 'play'}


def norm(w):
    w = re.sub(r'[^a-z0-9]', '', w.lower())
    return SAME.get(w, w)


def best_path(A, H):
    """Order-preserving best match of two word lists (repeated choruses stay in the right place)."""
    memo = {}

    def sim(x, y):
        if (x, y) not in memo:
            memo[x, y] = 2. if x == y else (.8 if len(y) > 2 and difflib.SequenceMatcher(None, x, y).ratio() >= .7 else -1.5)
        return memo[x, y]
    n, m = len(A), len(H)
    S = np.zeros((n + 1, m + 1))
    S[:, 0], S[0, :] = -.45 * np.arange(n + 1), -.45 * np.arange(m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            S[i, j] = max(S[i - 1, j - 1] + sim(A[i - 1], H[j - 1]), S[i - 1, j] - .45, S[i, j - 1] - .45)
    out, i, j = [], n, m
    while i and j:
        q = sim(A[i - 1], H[j - 1])
        if abs(S[i, j] - S[i - 1, j - 1] - q) < 1e-9:
            if q > 0:
                out.append((i - 1, j - 1))
            i, j = i - 1, j - 1
        elif abs(S[i, j] - S[i - 1, j] + .45) < 1e-9:
            i -= 1
        else:
            j -= 1
    return out[::-1]


def fit(heard, data=DATA, duration=None):
    """heard: [(word, start, end)]. Returns (song dict, share of words matched)."""
    grid = lipsync.Song.__new__(lipsync.Song)
    real_exists = os.path.exists
    try:                                             # always start from the plain 120 BPM grid
        os.path.exists = lambda p: False if str(p).endswith('song.json') else real_exists(p)
        grid.__init__(data)
    finally:
        os.path.exists = real_exists
    lyr, seen = [], {}
    for a, z, b, w, _ in grid.syll:
        k = seen.setdefault(b, [])
        ws = lipsync.words_of(grid.lines[b]['text'])
        if not k or k[-1][2] <= 0:
            k.append([len(k), a, len(lipsync.W[w])])
            lyr.append((b, len(k) - 1, w, a))
        k[-1][2] -= 1
    A, H = [norm(x[2]) for x in lyr], [norm(h[0]) for h in heard]
    pairs = [(lyr[i], heard[j]) for i, j in best_path(A, H)]
    share = len(pairs) / len(lyr)
    if len(pairs) < 12:
        return None, share
    n = np.array([p[0][3] for p in pairs], float)
    t = np.array([p[1][1] for p in pairs], float)
    i, j = np.triu_indices(len(n), 1)
    far = n[j] - n[i] > 90
    slope = float(np.median((t[j] - t[i])[far] / (n[j] - n[i])[far]))
    starts, conf = np.full(31, np.nan), []
    for b in range(30):
        q = [(tt - slope * (nn - 48 * b)) for nn, tt, p in zip(n, t, pairs) if p[0][0] == b]
        if len(q) >= 2:
            starts[b] = np.median(q)
    ok = ~np.isnan(starts)
    # throw away bars that break the order (mis-heard repeats)
    idx = np.nonzero(ok)[0]
    for _ in range(5):
        r = starts[idx] - 48 * slope * idx
        loc = np.array([np.median(r[max(0, k - 2):k + 3]) for k in range(len(r))])
        bad = np.abs(r - loc) > 48 * slope * .6
        if not bad.any():
            break
        idx = idx[~bad]
    full = np.interp(np.arange(31), idx, starts[idx])
    for b in range(31):
        if b < idx[0]:
            full[b] = starts[idx[0]] - (idx[0] - b) * 48 * slope
        if b > idx[-1]:
            full[b] = starts[idx[-1]] + (b - idx[-1]) * 48 * slope
    shift = max(0., -full[0])
    if shift:
        full[0] = 0.
    full = np.maximum.accumulate(full + np.arange(31) * 1e-3)
    if duration:
        full[30] = max(min(full[30], duration), full[29] + 1.)
    words = []
    for (b, k, w, _), (_, s, e) in pairs:
        if full[b] - .3 <= s <= full[b + 1] + .3:
            words.append([b, k, round(float(s), 3), round(float(min(max(e, s + .10), s + .9)), 3)])
    return {'bars': [round(float(x), 3) for x in full], 'words': words, 'bpm': round(240 / (48 * slope), 1)}, share


def listen(path):
    from faster_whisper import WhisperModel
    hint = ' '.join(l['text'] for l in json.load(open(os.path.join(DATA, 'lyrics.json')))['lines'][:14])
    try:
        m = WhisperModel('medium.en', device='cuda', compute_type='float16')
        seg, info = m.transcribe(path, word_timestamps=True, initial_prompt=hint, condition_on_previous_text=False)
        seg = list(seg)
    except Exception as e:
        print('GPU listening failed (%s), using CPU' % e)
        m = WhisperModel('small.en', device='cpu', compute_type='int8')
        seg, info = m.transcribe(path, word_timestamps=True, initial_prompt=hint, condition_on_previous_text=False)
        seg = list(seg)
    return [(p, w.start, w.end) for s in seg for w in (s.words or []) for p in [w.word.strip()] if p], info.duration


if __name__ == '__main__':
    heard, dur = listen(sys.argv[1])
    song, share = fit(heard, DATA, dur)
    print('Song is %.1f s. Recognised %.0f%% of the lyric words.' % (dur, share * 100))
    if song is None or share < .35:
        print('Could not follow the singing well enough, so the plain 120 BPM grid is used.\nCheck the table below, and fix the times by hand if they are wrong.')
        song = {'bars': [round(i * dur / 30 if dur < 90 else i * 2.0, 3) for i in range(31)], 'words': []}
    json.dump(song, open(os.path.join(DATA, 'song.json'), 'w'))
    for i, l in enumerate(json.load(open(os.path.join(DATA, 'lyrics.json')))['lines']):
        print('%2d  %6.2f s  %s' % (i + 1, song['bars'][i], l['text']))
