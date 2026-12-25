"""Save Ovi on his own (rigged, with mouth/eye controls) in a small studio scene. python make_character.py out.blend"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, ovi, preview, bl as B
from build_all import render_settings

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = 'Ovi'
r = ovi.build()
r['vsmile'] = 1.0
cam = preview.studio((1080, 1080), 64)
render_settings(sc, 1080, 1080, 64)
from mathutils import Vector
t = Vector((0, 0, .5))
cam.location = (.55, -2.7, .80)
cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 70
txt = bpy.data.texts.new('README_Ovi')
txt.write("""Ovi - rigged character, 1.0 m tall, faces -Y.

Pose: select Ovi_rig, switch to Pose Mode, rotate bones (arms, fingers, legs, spine, head).
Face: select Ovi_rig in Object Mode, open Object Properties > Custom Properties:
  vsmile vA vE vO vU vM vL   mouth shapes, 0 to 1 (use one at a time, or blend)
  blink, happy               eyelids, 0 to 1
  look_x, look_z             eye direction, -1 to 1
  brow                       eyebrows, -1 to 1
Right-click any of them > Insert Keyframe to animate.
""")
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[1]), compress=True)
