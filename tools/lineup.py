"""Import delivered FBXs side by side (true relative scale) into a lineup .blend whose LOW collection review_render can frame.
  blender -b --factory-startup --python tools/lineup.py -- --assets A,B,... --out lineup.blend [--gap 1.0]
"""
import bpy, sys, os, argparse
argv = sys.argv[sys.argv.index("--") + 1:]
p = argparse.ArgumentParser(); p.add_argument("--assets"); p.add_argument("--out"); p.add_argument("--gap", type=float, default=1.0)
a = p.parse_args(argv)
FBX = r"C:\1h-barry\机器坏人的program\SandBox\output\FBX"
bpy.ops.wm.read_factory_settings(use_empty=True)
low = bpy.data.collections.new("LOW"); bpy.context.scene.collection.children.link(low)
x = 0.0
for n in a.assets.split(","):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(FBX, n + ".fbx"))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    xs = [(o.matrix_world @ v.co).x for o in new if o.type == "MESH" for v in o.data.vertices]
    w = max(xs) - min(xs)
    for o in new:
        for c in o.users_collection: c.objects.unlink(o)
        low.objects.link(o)
        o.location.x += x + w / 2 - (min(xs) + max(xs)) / 2
    x += w + a.gap
bpy.ops.wm.save_as_mainfile(filepath=a.out)
print("LINEUP", a.out)
