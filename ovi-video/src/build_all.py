"""Build the whole production file: 18 Blender scenes that share one cast and one timeline.

python build_all.py [out.blend] [--chars-only]
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
import bl as B, ovi, friends, sets, anim, lipsync

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')


def render_settings(sc, w=1920, h=1080, samples=64):
    r = sc.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.fps = 24
    r.image_settings.file_format = 'PNG'
    r.use_persistent_data = True
    r.use_motion_blur = False
    c = sc.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, .03
    c.use_denoising = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 5, 3, 2, 2, 4
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    sc.view_settings.exposure = 0


def cam_for(sc, sh, song):
    cd = bpy.data.cameras.new('Cam_' + sh['id'])
    o = bpy.data.objects.new('Cam_' + sh['id'], cd)
    sc.collection.objects.link(o)
    k = sh['camera']
    cd.lens = k['lens']
    cd.sensor_width = 36
    cd.clip_end = 200
    a, z = sc.frame_start, sc.frame_end
    mv = anim.V
    o.rotation_mode = 'QUATERNION'
    last = None
    for i in range(a, z + 1):
        t = (i - a) / max(z - a, 1)
        t = t * t * (3 - 2 * t)
        p = mv(*k['from']) * (1 - t) + mv(*k['to']) * t
        l = mv(*k['look_from']) * (1 - t) + mv(*k['look_to']) * t
        if i in (a, z) or (i - a) % 4 == 0:
            o.location = p
            q = Vector(l - p).to_track_quat('-Z', 'Y')
            if last and q.dot(last) < 0:
                q.negate()
            last = q
            o.rotation_quaternion = q
            o.keyframe_insert('location', frame=i)
            o.keyframe_insert('rotation_quaternion', frame=i)
    sc.camera = o


def main(out, chars=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    base = bpy.context.scene
    base.name = 'CAST'
    base.render.fps = 24
    root = base.collection
    rigs = {'ovi': ovi.build(root), 'car': friends.build_car(root), 'duck': friends.build_duck(root), 'bunny': friends.build_bunny(root), 'sun': friends.build_sun(root)}
    cc = {'ovi': 'OVI', 'car': 'CAR', 'duck': 'DUCK', 'bunny': 'BUNNY', 'sun': 'SUN'}
    S = {'bedroom': sets.bedroom(root), 'garden': sets.garden(root), 'playground': sets.playground(root)}
    song = lipsync.Song(DATA)
    shots = json.load(open(os.path.join(DATA, 'shots.json')))
    anim.animate(rigs, shots, song)
    for sh in shots:
        sc = bpy.data.scenes.new('%s_%s' % (sh['id'], sh['set']))
        sc.frame_start = song.frame(sh['start'] - 1)
        sc.frame_end = min(song.frame(sh['end']) - 1, song.last)
        render_settings(sc)
        c, w = S[sh['set']]
        sc.collection.children.link(c)
        sc.world = w
        for k in sh['cast']:
            sc.collection.children.link(bpy.data.collections[cc[k]])
        cam_for(sc, sh, song)
        sc.frame_set(sc.frame_start)
    for n, (c, w) in S.items():
        root.children.unlink(c)
    for i, (k, x) in enumerate(cc.items()):
        pass
    render_settings(base)
    base.world = S['garden'][1]
    base.frame_start, base.frame_end = 1, song.last
    bpy.context.window.scene = bpy.data.scenes[1] if bpy.context.window else base
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True)
    print('saved', out, os.path.getsize(out) // 1024, 'KB', len(bpy.data.scenes), 'scenes', song.last, 'frames')


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    main(a[0] if a else 'ovi_song.blend')
