"""Packs src/, data/ and fonts/ into one self-contained Colab notebook."""
import base64, io, os, textwrap, zipfile
import nbformat as nbf

H = os.path.dirname(os.path.abspath(__file__))
b = io.BytesIO()
with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for d in ('src', 'data', 'fonts'):
        for n in sorted(os.listdir(os.path.join(H, d))):
            if n.endswith(('.py', '.json', '.ttf', '.txt')) and n != 'song.json':
                z.write(os.path.join(H, d, n), d + '/' + n)
blob = '\n'.join(textwrap.wrap(base64.b64encode(b.getvalue()).decode(), 200))
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []
C.append(md("""# Beep Beep, Ovi! - render and edit on Colab

1. **Runtime > Change runtime type > T4 GPU > Save** (do this first)
2. Run the cells from top to bottom. Step 1 asks for Google Drive permission, step 2 asks for your Suno song.
3. Look at the test pictures in step 5 before starting the long render in step 6.

**Free Colab account:** keep 720p, keep this browser tab open and the computer awake while it renders. If Google says the GPU limit is reached, come back later (often the next day) and run all the cells again.

Everything is saved in **Google Drive > Ovi_Video**. If Colab disconnects, just run all the cells again: finished frames are kept and the render continues."""))
C.append(code("""#@title 1. Connect Google Drive and unpack the project
import base64, io, os, zipfile, subprocess, sys, shutil, glob, json, hashlib
if subprocess.run('nvidia-smi', shell=True, capture_output=True).returncode:
    raise SystemExit('No GPU. Choose Runtime > Change runtime type > T4 GPU, then run again.')
from google.colab import drive, files
drive.mount('/content/drive')
OUT = '/content/drive/MyDrive/Ovi_Video'
P = '/content/ovi'
os.makedirs(OUT, exist_ok=True)
BLOB = '''
""" + blob + """
'''
zipfile.ZipFile(io.BytesIO(base64.b64decode(BLOB))).extractall(P)
print('Ready:', sorted(os.listdir(P)))"""))
C.append(code("""#@title 2. Upload your Suno song (mp3 or wav)
#@markdown Tick this to replace a song you uploaded before.
replace_song = False #@param {type:"boolean"}
old = sorted(glob.glob(OUT + '/song.*'))
old = [f for f in old if f.lower().endswith(('.mp3', '.wav', '.m4a'))]
if old and not replace_song:
    SONG = old[0]
else:
    up = files.upload()
    if not up:
        raise SystemExit('No file chosen. Run this cell again.')
    n = list(up)[0]
    ext = os.path.splitext(n)[1].lower()
    if ext not in ('.mp3', '.wav', '.m4a'):
        raise SystemExit('Please upload an mp3, wav or m4a file.')
    for f in old:
        os.rename(f, f + '.old')
    SONG = OUT + '/song' + ext
    shutil.move(n, SONG)
    if os.path.exists(OUT + '/song.json'):
        os.remove(OUT + '/song.json')
print('Song:', SONG)"""))
C.append(code("""%%bash
#@title 3. Install Blender (as a Python package) and the listening tool
set -e
pip -q install uv faster-whisper
apt-get -qq update && apt-get -qq install -y libxi6 libxkbcommon0 libsm6 libxrender1 libxfixes3 libxxf86vm1 libgl1 libegl1 > /dev/null
uv venv -q --clear -p 3.13 /content/bl
uv pip install -q -p /content/bl/bin/python bpy==5.3.1 numpy scikit-image scipy pillow
/content/bl/bin/python -c "import bpy; print('Blender', bpy.app.version_string)" """))
C.append(code("""#@title 4. Listen to the song and time the lips, dance and subtitles to it
sj = OUT + '/song.json'
if os.path.exists(sj):
    shutil.copy(sj, P + '/data/song.json')
    print('Using the timing saved earlier (delete song.json in Drive to redo it).')
else:
    subprocess.run([sys.executable, P + '/src/align.py', SONG], check=True)
    shutil.copy(P + '/data/song.json', sj)
S = json.load(open(sj))
#@markdown Only if a line in the table is wrong: type `line=seconds`, for example `3=4.2, 7=12.5`, and run this cell again.
fix = "" #@param {type:"string"}
for q in [x for x in fix.replace(' ', '').split(',') if x]:
    k, v = q.split('=')
    S['bars'][int(k) - 1] = float(v)
    S['words'] = [w for w in S['words'] if w[0] != int(k) - 1]
if any(b <= a for a, b in zip(S['bars'], S['bars'][1:])):
    raise SystemExit('The line times must go up from line to line. Please check the numbers.')
json.dump(S, open(sj, 'w')); shutil.copy(sj, P + '/data/song.json')
for i, l in enumerate(json.load(open(P + '/data/lyrics.json'))['lines']):
    print('%2d  %6.2f s  %s' % (i + 1, S['bars'][i], l['text']))
print('Video length: %.1f s' % (S['bars'][30] - S['bars'][0]))"""))
C.append(code("""#@title 5. Build the Blender scenes and show test pictures
quality = "720p" #@param ["720p", "1080p"]
RES = {'720p': '1280x720', '1080p': '1920x1080'}[quality]
SPP = 48
BL = '/content/bl/bin/python'
def run(*c):
    p = subprocess.Popen(list(map(str, c)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    tail = []
    for l in p.stdout:
        tail = (tail + [l])[-25:]
        if any(k in l for k in ('left', 'GPU', 'saved', 'DONE', 'to render', 'Finished', 'not rendered')):
            print(l.strip(), flush=True)
    if p.wait():
        print(''.join(tail)); raise SystemExit('This step failed. Copy the text above and send it to Claude.')
run(BL, P + '/src/build_all.py', '/content/ovi_song.blend')
shutil.copy('/content/ovi_song.blend', OUT + '/ovi_song.blend')
code_hash = hashlib.md5(b''.join(open(f, 'rb').read() for f in sorted(glob.glob(P + '/src/*.py') + glob.glob(P + '/data/*.json')))).hexdigest()[:8]
FR = OUT + '/frames_%s_%s' % (quality, code_hash)
sys.path.insert(0, P + '/src')
import importlib, lipsync; importlib.reload(lipsync)
SG = lipsync.Song(P + '/data')
from IPython.display import Image, display
for n in (60, 230, 606, 1035, 1230):
    f = SG.frame(n)
    run(BL, P + '/src/render.py', '/content/ovi_song.blend', FR, '--res', RES, '--spp', SPP, '--gpu', '--start', f, '--end', f)
    display(Image(FR + '/f%05d.png' % f, width=640))"""))
C.append(code("""#@title 6. Render every frame (long; safe to stop and run again)
run(BL, P + '/src/render.py', '/content/ovi_song.blend', FR, '--res', RES, '--spp', SPP, '--gpu')"""))
C.append(code("""#@title 7. Edit: join the frames, song and singing subtitles
MP4 = OUT + '/Beep_Beep_Ovi_%s.mp4' % quality
run(sys.executable, P + '/src/edit.py', FR, SONG, MP4, '--height', RES.split('x')[1])
from IPython.display import HTML
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', MP4, '-vf', 'scale=-2:360', '-c:a', 'copy', '/content/small.mp4'], check=True)
display(HTML('<video controls width=640 src="data:video/mp4;base64,%s"></video>' % base64.b64encode(open('/content/small.mp4', 'rb').read()).decode()))
print('Your video is in Google Drive > Ovi_Video >', os.path.basename(MP4))"""))
nb = nbf.v4.new_notebook(cells=C, metadata={'accelerator': 'GPU', 'colab': {'gpuType': 'T4', 'provenance': []}, 'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}})
nbf.write(nb, os.path.join(H, 'Ovi_Render_Colab.ipynb'))
print('notebook', os.path.getsize(os.path.join(H, 'Ovi_Render_Colab.ipynb')) // 1024, 'KB')
