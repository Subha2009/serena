"""python still.py file.blend out_dir WxH samples frame [frame ...]  -> one still per frame, in the scene that owns it"""
import sys, bpy, time
f, out, res, spp = sys.argv[1:5]
bpy.ops.wm.open_mainfile(filepath=f)
for fr in map(int, sys.argv[5:]):
    sc = next(s for s in bpy.data.scenes if s.name != 'CAST' and s.frame_start <= fr <= s.frame_end)
    sc.render.resolution_x, sc.render.resolution_y = map(int, res.split('x'))
    sc.cycles.samples = int(spp)
    sc.render.use_persistent_data = False
    if bpy.context.window:
        bpy.context.window.scene = sc
    sc.frame_set(fr)
    sc.render.filepath = '%s/f%04d.png' % (out, fr)
    t = time.time()
    print('win', bpy.context.window is not None, bpy.context.scene.name)
    bpy.ops.render.render(write_still=True, scene=sc.name)
    print('STILL', sc.name, fr, round(time.time() - t, 1), flush=True)
