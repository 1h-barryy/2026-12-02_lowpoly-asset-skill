"""Scene review renders (EEVEE, Standard view transform, sun + sky) of a composed .blend. Review-only.
  blender -b --python tools/render_scene.py -- --blend X.blend --out DIR [--views game,edge,top,low] [--res 1920x1080]
Game camera (assumed, no Unity camera given): from the front edge (-Y) looking +Y at the board centre, 50 deg down,
35 mm, distance auto-fit so the whole board plus a 12 m left strip and its 12 m ridge are in frame.
"""
import bpy, sys, os, math, argparse
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:]
p = argparse.ArgumentParser()
p.add_argument("--blend"); p.add_argument("--out"); p.add_argument("--views", default="game,edge,top,low")
p.add_argument("--res", default="1920x1080")
a = p.parse_args(argv)
bpy.ops.wm.open_mainfile(filepath=a.blend)
sc = bpy.context.scene
os.makedirs(a.out, exist_ok=True)
rx, ry = map(int, a.res.split("x"))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, 100
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = eng; break
    except TypeError:
        pass
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
try:
    sc.eevee.taa_render_samples = 32
    sc.eevee.use_shadows = True
except AttributeError:
    pass
w = bpy.data.worlds.new("_sky"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.42, 0.50, 0.72, 1); bg.inputs[1].default_value = 0.9
sun = bpy.data.objects.new("_sun", bpy.data.lights.new("_sun", "SUN"))
sun.data.energy = 3.2; sun.data.angle = math.radians(3)
sun.data.color = (1.0, 0.96, 0.9)
sun.rotation_euler = (math.radians(42), 0, math.radians(-35))   # light from front-right, high
sc.collection.objects.link(sun)

cam = bpy.data.objects.new("_cam", bpy.data.cameras.new("_cam")); sc.collection.objects.link(cam); sc.camera = cam


def aim(loc, target):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def fit(target, el, az, pts, lens=35.0, margin=0.03):
    cam.data.type = "PERSP"; cam.data.lens = lens; cam.data.sensor_width = 36
    d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)),
                math.sin(math.radians(el))))
    for D in [x * 0.5 for x in range(20, 600)]:
        aim(Vector(target) + d * D, target)
        bpy.context.view_layer.update()
        ok = all(margin <= c.x <= 1 - margin and margin <= c.y <= 1 - margin and c.z > 0
                 for c in (world_to_camera_view(sc, cam, Vector(q)) for q in pts))
        if ok:
            return D
    return None


def shot(name):
    sc.render.filepath = os.path.join(a.out, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDER", sc.render.filepath)


GX, L = -20.04, 22.75
for v in a.views.split(","):
    if v == "game":   # whole board, symmetric about x = 0 (strip mirrored into the fit so the board stays centred)
        pts = [(sx * 32.6, sy * L, 0) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 30, sy * 21, 12) for sx in (-1, 1) for sy in (-1, 1)]
        D = fit((0, 0, 0), 50, 0, pts); print("GAMECAM dist", D, "loc", tuple(round(c, 2) for c in cam.location))
        shot("game_camera")
    elif v == "edge":  # same angle, framed on the strip
        pts = [(GX + 3, sy * L, 0) for sy in (-1, 1)] + [(-32.6, sy * L, 0) for sy in (-1, 1)] + [(-30, sy * 21, 12) for sy in (-1, 1)]
        fit((-26.0, 0, 2.0), 50, 0, pts); shot("game_angle_edge")
    elif v == "top":
        cam.data.type = "ORTHO"; cam.data.ortho_scale = 50
        aim((-24.0, 0, 80), (-24.0, 0, 0)); cam.rotation_euler = (0, 0, 0); shot("top")
    elif v == "low":   # from the grid looking out at the edge (what a unit standing near the edge sees)
        cam.data.type = "PERSP"; cam.data.lens = 24
        aim((-8.0, -6.0, 6.0), (-26.0, 4.0, 4.0)); shot("from_grid")
