"""Quick studio renders: preview.py <module> <out_prefix> [views] [res] [samples]"""
import sys, os, math, importlib, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import bl as B


def studio(res=(700, 800), samples=24):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    w = bpy.data.worlds.new('W')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .86, 1, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .75
    for loc, e, s, c in (((-2, -3, 3), 95, 2.0, (1, .95, .88)), ((2.5, -2, 1.5), 30, 2.5, (.9, .95, 1)), ((0, 3, 2.5), 60, 1.5, (1, 1, 1))):
        l = bpy.data.lights.new('k', 'AREA')
        l.energy, l.size, l.color = e, s, c
        o = bpy.data.objects.new('k', l)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, .5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=20)
    bpy.context.object.data.materials.append(B.mat('Floor', '#f3e3c8', rough=.9))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def shoot(cam, path, az=0, dist=3.4, tz=.5, lens=70, h=.12, tx=0):
    a = math.radians(az)
    t = Vector((tx, 0, tz))
    cam.location = t + Vector((math.sin(a) * dist, -math.cos(a) * dist, h * dist))
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
