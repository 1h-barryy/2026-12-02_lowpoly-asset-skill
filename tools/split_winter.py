"""Split the approved Winter Mountain composition into deliverables, one master .blend each (LOW collection, one mesh
named exactly the asset), ready for export_fbx_unity.py.
  blender -b --factory-startup --python tools/split_winter.py

Chunks: 4 along the edge, boundaries at cliff/wall seams; each object goes whole to the chunk holding its bbox centre
(overhang into the neighbour is fine: pieces interpenetrate), the snow patch is bisected at the boundaries.
Chunk pivot = bottom-start corner: (grid edge x = -20.04, chunk start along the edge, z 0).
Reusable pieces: pivot at their base anchor (trunk base / cluster centre / main stone), z 0. The rune stone is turned so
its glyph faces -Y (batch front). Writes output/winter_targets.json (authored W/H/D) for bbox_check.py.
"""
import bpy, bmesh, os, sys, json, math, importlib.util
from mathutils import Vector, Matrix

ROOT = r"C:\1h-barry\机器坏人的program\SandBox"
EDGE = os.path.join(ROOT, "EN_WinterMountain_Edge")
SRC = os.path.join(EDGE, "EN_WinterMountain_Edge_compose.blend")
OUT = os.path.join(EDGE, "deliver")
sys.path.insert(0, os.path.join(ROOT, "tools"))
spec = importlib.util.spec_from_file_location("compose", os.path.join(EDGE, "build", "compose.py"))
CP = importlib.util.module_from_spec(spec); spec.loader.exec_module(CP)

BOUNDS = [-22.75, -12.1, -0.5, 11.2, 22.75]
MAT_ORDER = ["MAT_Stone", "MAT_Snow", "MAT_Bark_Dark", "MAT_Frost", "MAT_Crystal_Emissive", "MAT_Rune_Emissive"]


def anchor(table, i):
    return CP.P(table[i][0], table[i][1])


PIECES = {  # asset name -> (source object, anchor xy, rotate deg about the anchor)
    "EN_WinterEdge_Crystal_01": ("WM_Crystal_01", anchor(CP.CRYSTALS, 0), 0),
    "EN_WinterEdge_Crystal_02": ("WM_Crystal_02", anchor(CP.CRYSTALS, 1), 0),
    "EN_WinterEdge_Crystal_03": ("WM_Crystal_03", anchor(CP.CRYSTALS, 2), 0),
    "EN_WinterEdge_Crystal_04": ("WM_Crystal_04", anchor(CP.CRYSTALS, 3), 0),
    "EN_WinterEdge_Debris_01": ("WM_Debris_09", anchor(CP.DEBRIS, 8), 0),   # small 0.30
    "EN_WinterEdge_Debris_02": ("WM_Debris_04", anchor(CP.DEBRIS, 3), 0),   # medium 0.40
    "EN_WinterEdge_Debris_03": ("WM_Debris_02", anchor(CP.DEBRIS, 1), 0),   # large 0.50
    "EN_WinterEdge_Tree_Bare_01": ("WM_Tree_Bare_01", anchor(CP.TREES, 0), 0),
    "EN_WinterEdge_Tree_Bare_02": ("WM_Tree_Bare_02", anchor(CP.TREES, 1), 0),
    "EN_WinterEdge_Tree_Bare_03": ("WM_Tree_Bare_03", anchor(CP.TREES, 2), 0),
    "EN_WinterEdge_RuneStone": ("WM_RuneStone_Snow", CP.P(CP.RUNE[0], CP.RUNE[1]), -90.0 - CP.RUNE[4]),
}


def gather(objs, cut=None):
    """Join objects into one bmesh with unified material slots. cut=(y0, y1) bisects and keeps y0..y1."""
    used = []
    bm = bmesh.new()
    for ob in objs:
        me = ob.data.copy()
        me.transform(ob.matrix_world)
        names = [m.name.split(".")[0] for m in me.materials]
        for p in me.polygons:
            n = names[p.material_index]
            if n not in used:
                used.append(n)
        remap = {}
        for i, n in enumerate(names):
            remap[i] = n
        part = bmesh.new(); part.from_mesh(me)
        for f in part.faces:
            f.material_index = MAT_ORDER.index(remap[f.material_index])
        if cut and ob.name == "WM_SnowPatch":
            for co, no in (((0, cut[0], 0), (0, -1, 0)), ((0, cut[1], 0), (0, 1, 0))):
                geom = part.verts[:] + part.edges[:] + part.faces[:]
                bmesh.ops.bisect_plane(part, geom=geom, plane_co=co, plane_no=no, clear_outer=True)
        tmp = bpy.data.meshes.new("_tmp"); part.to_mesh(tmp); part.free()
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp); bpy.data.meshes.remove(me)
    order = [n for n in MAT_ORDER if n in used]
    for f in bm.faces:
        f.material_index = order.index(MAT_ORDER[f.material_index])
    return bm, order


def save(name, bm, mats):
    src_mats = {m.name.split(".")[0]: m for m in bpy.data.materials}
    keep = [src_mats[n] for n in mats]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in keep:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    for o in list(bpy.data.objects):
        if o is not ob:
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    low = bpy.data.collections.new("LOW"); bpy.context.scene.collection.children.link(low)
    low.objects.link(ob)
    d = ob.dimensions
    bpy.context.scene["target_height_m"] = round(d.z, 4)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    folder = os.path.join(OUT, name)
    os.makedirs(os.path.join(folder, "exports"), exist_ok=True)
    path = os.path.join(folder, name + "_master.blend")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=path)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    zmin = min(v.co.z for v in me.vertices)
    print("PART %-28s W %.3f H %.3f D %.3f tris %d zmin %.4f mats %s" % (name, d.x, d.z, d.y, tris, zmin, ",".join(mats)))
    return dict(W=round(d.x, 3), H=round(d.z, 3), D=round(d.y, 3), tris=tris)


targets = {}
for i in range(4):
    bpy.ops.wm.open_mainfile(filepath=SRC)
    y0, y1 = BOUNDS[i], BOUNDS[i + 1]
    objs = []
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.name.startswith("WM_"):
            continue
        if o.name == "WM_SnowPatch":
            objs.append(o); continue
        ys = [(o.matrix_world @ Vector(c)).y for c in o.bound_box]
        cy = (min(ys) + max(ys)) / 2
        if y0 <= cy < y1 or (i == 3 and cy >= y1) or (i == 0 and cy < y0):
            objs.append(o)
    bm, mats = gather(objs, cut=(y0, y1))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(-CP.GRID_X, -y0, 0))
    name = "EN_WinterEdge_Chunk_%02d" % (i + 1)
    t = save(name, bm, mats)
    t.update(start=y0, end=y1, pieces=len(objs))
    targets[name] = t

for name, (src, at, rot) in PIECES.items():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    bm, mats = gather([bpy.data.objects[src]])
    if rot:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(at[0], at[1], 0), matrix=Matrix.Rotation(math.radians(rot), 3, "Z"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(-at[0], -at[1], 0))
    targets[name] = save(name, bm, mats)

json.dump(targets, open(os.path.join(ROOT, "output", "winter_targets.json"), "w"), indent=2)
print("TARGETS written", len(targets))
