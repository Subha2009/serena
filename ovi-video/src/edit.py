"""Cut the frames together with the song and karaoke subtitles.

python edit.py frames_dir song.mp3 out.mp4 [--step 1] [--height 1080]
"""
import argparse, glob, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lipsync

HERE = os.path.dirname(os.path.abspath(__file__))
DATA, FONTS = os.path.join(HERE, '..', 'data'), os.path.join(HERE, '..', 'fonts')


def ts(t):
    t = max(t, 0)
    return '%d:%02d:%05.2f' % (t // 3600, t % 3600 // 60, t % 60)


def subtitles(song, path):
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Kids,Fredoka Ovi,86,&H004DE1FF,&H00FFFFFF,&H00A8501E,&H64000000,-1,0,0,0,100,100,1,0,1,8,3,2,60,60,46,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for b, l in enumerate(song.lines):
        t0 = song.seconds(48 * b) - song.offset
        t1 = song.seconds(48 * (b + 1)) - song.offset
        syl = [s for s in song.syll if s[2] == b]
        words, i = l['text'].split(), 0
        starts = []
        for w in words:
            for p in lipsync.words_of(w):
                starts.append((song.seconds(syl[i][0]) - song.offset, w))
                i += len(lipsync.W[p])
        t0 = min(t0, starts[0][0])
        parts, cur = [], t0
        lead = max(0, starts[0][0] - t0)
        txt = '{\\fad(90,70)\\fscx88\\fscy88\\t(0,130,\\fscx104\\fscy104)\\t(130,220,\\fscx100\\fscy100)}{\\k%d}' % round(lead * 100)
        for k, (s, w) in enumerate(starts):
            e = starts[k + 1][0] if k + 1 < len(starts) else t1
            txt += '{\\kf%d}%s ' % (max(1, round(min(e - s, .45) * 100)), w)
            gap = e - s - .45
            if gap > 0 and k + 1 < len(starts):
                txt += '{\\k%d}' % round(gap * 100)
        ev.append('Dialogue: 0,%s,%s,Kids,,0,0,0,,%s' % (ts(t0), ts(t1 - .02), txt.strip()))
    open(path, 'w').write(head + '\n'.join(ev) + '\n')


def srt(song, path):
    f = lambda t: '%02d:%02d:%06.3f' % (t // 3600, t % 3600 // 60, t % 60)
    out = []
    for b, l in enumerate(song.lines):
        a, z = song.seconds(48 * b) - song.offset, song.seconds(48 * (b + 1)) - song.offset
        out.append('%d\n%s --> %s\n%s\n' % (b + 1, f(a).replace('.', ','), f(z - .02).replace('.', ','), l['text']))
    open(path, 'w').write('\n'.join(out))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('frames'); ap.add_argument('audio'); ap.add_argument('out')
    ap.add_argument('--step', type=int, default=1); ap.add_argument('--height', type=int, default=1080)
    a = ap.parse_args()
    song = lipsync.Song(DATA)
    want = list(range(1, song.last + 1, a.step))
    miss = [f for f in want if not os.path.exists(os.path.join(a.frames, 'f%05d.png' % f))]
    if miss:
        sys.exit('%d frames are not rendered yet (first: %d). Run the render step again; it continues where it stopped.' % (len(miss), miss[0]))
    base = os.path.splitext(os.path.abspath(a.out))[0]
    subtitles(song, base + '.ass')
    srt(song, base + '.srt')
    lst = base + '_frames.txt'
    with open(lst, 'w') as f:
        for k in want:
            f.write("file '%s'\nduration %.6f\n" % (os.path.abspath(os.path.join(a.frames, 'f%05d.png' % k)), a.step / 24))
    dur = song.last / 24
    esc = lambda p: os.path.abspath(p).replace('\\', '/').replace(':', '\\:').replace("'", "\\'")
    vf = "fps=24,scale=-2:%d:flags=lanczos,ass='%s':fontsdir='%s',fade=t=in:d=0.25,fade=t=out:st=%.2f:d=0.6,format=yuv420p" % (a.height, esc(base + '.ass'), esc(FONTS), dur - .6)
    cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-ss', '%.3f' % song.offset, '-i', a.audio, '-vf', vf,
           '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.2f:d=0.8,apad' % (dur - .8), '-map', '0:v', '-map', '1:a', '-t', '%.3f' % dur,
           '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', a.out]
    subprocess.run(cmd, check=True)
    os.remove(lst)
    print('Finished video:', a.out, '%.1f s' % dur)
