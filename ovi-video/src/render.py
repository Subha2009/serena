"""Render frames, one PNG each, skipping any that already exist (safe to stop and restart).

python render.py file.blend out_dir [--res 1920x1080] [--spp 48] [--step 1] [--start N --end N] [--gpu] [--part i/n]
"""
import argparse, os, sys, time
import bpy

ap = argparse.ArgumentParser()
ap.add_argument('blend'); ap.add_argument('out')
ap.add_argument('--res', default='1920x1080'); ap.add_argument('--spp', type=int, default=48)
ap.add_argument('--step', type=int, default=1); ap.add_argument('--start', type=int, default=1); ap.add_argument('--end', type=int, default=10 ** 6)
ap.add_argument('--gpu', action='store_true'); ap.add_argument('--part', default='1/1')
a = ap.parse_args([x for x in sys.argv[1:] if x != '--'])
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend))
os.makedirs(a.out, exist_ok=True)
device = 'CPU'
if a.gpu:
    pr = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = kind
            pr.get_devices()
            if any(d.type == kind for d in pr.devices):
                for d in pr.devices:
                    d.use = d.type == kind
                device = 'GPU'
                print('GPU:', kind, [d.name for d in pr.devices if d.use], flush=True)
                break
        except Exception as e:
            print(kind, 'not available:', e, flush=True)
    if device == 'CPU':
        sys.exit('No GPU found. In Colab choose Runtime > Change runtime type > T4 GPU, then run again.')
scenes = sorted([s for s in bpy.data.scenes if s.name != 'CAST'], key=lambda s: s.frame_start)
pi, pn = map(int, a.part.split('/'))
todo = []
for s in scenes:
    fr = [f for f in range(s.frame_start, s.frame_end + 1) if a.start <= f <= a.end and (f - 1) % a.step == 0]
    todo += [(s, f) for f in fr]
todo = [t for i, t in enumerate(todo) if i * pn // len(todo) == pi - 1]
todo = [(s, f) for s, f in todo if not os.path.exists(os.path.join(a.out, 'f%05d.png' % f))]
print(len(todo), 'frames to render', flush=True)
t0, cur = time.time(), None
for i, (s, f) in enumerate(todo):
    if s is not cur:
        cur = s
        if bpy.context.window:
            bpy.context.window.scene = s
        r = s.render
        r.resolution_x, r.resolution_y = map(int, a.res.split('x'))
        r.resolution_percentage = 100
        r.use_persistent_data = True
        s.cycles.samples, s.cycles.device = a.spp, device
        if device == 'GPU':
            s.cycles.denoising_use_gpu = True
    s.frame_set(f)
    p = os.path.join(a.out, 'f%05d.png' % f)
    s.render.filepath = os.path.abspath(p + '.tmp.png')
    bpy.ops.render.render(write_still=True, scene=s.name)
    os.replace(p + '.tmp.png', p)
    if i % 10 == 9 or i == 0:
        e = (time.time() - t0) / (i + 1)
        print('%s frame %d  %d/%d  %.1f s/frame  about %.0f min left' % (s.name, f, i + 1, len(todo), e, e * (len(todo) - i - 1) / 60), flush=True)
print('RENDER DONE', flush=True)
