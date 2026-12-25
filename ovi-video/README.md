# Beep Beep, Ovi!

A 60-second 3D sing-along for young children, built in Blender from Python.

| File | What it is |
|---|---|
| `Ovi_character.blend` | Ovi on his own: rigged, with mouth, eye and brow controls (see the text block inside) |
| `Ovi_song_all_scenes.blend` | All 18 animated scenes with the full cast (planned 120 BPM timing, no sound) |
| `Ovi_Render_Colab.ipynb` | Upload to Google Colab, add the song, get the finished video |
| `data/lyrics.md`, `data/lyrics.json` | Lyrics, Suno style prompt, timing |
| `data/storyboard.md`, `data/shots.json` | 18-shot plan (`shots.json` drives the build) |
| `src/` | Models, sets, animation, lip-sync, render and edit scripts |

## How it fits together

1. `src/align.py song.mp3` finds when each line is sung and writes `data/song.json`. Without that file a plain 120 BPM grid is used.
2. `src/build_all.py ovi_song.blend` builds the cast, three sets and 18 scenes, timed to the song.
3. `src/render.py ovi_song.blend frames --gpu` renders frames and can be stopped and restarted.
4. `src/edit.py frames song.mp3 out.mp4` joins frames, song and karaoke subtitles.

Local use needs Python 3.13 with `bpy==5.3.1 numpy scipy scikit-image pillow`, plus ffmpeg.
After changing anything in `src/`, `data/` or `fonts/`, run `python make_notebook.py` (needs `nbformat`) to refresh the notebook.

The subtitle font is Fredoka (SIL Open Font License, see `fonts/OFL.txt`).
