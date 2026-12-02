"""Shared helpers for Batch 1 builds (standard in asset-standards.md, locked from EN_Rock_Winter).
Import from a build script:  sys.path.insert(0, <project>/tools); import batch_common as C
"""
import bpy, bmesh, sys, os, math, random, argparse
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "EN_Rock_Winter", "build"))
import _lib as L        # skill build template helpers (material, smart_uv, new_mesh_object, ...)

# locked colours (sRGB hex) — see asset-standards.md
COLORS = {
    "MAT_Stone": ("#455174", 0.9),
    "MAT_Snow": ("#b6defd", 0.6),
    "MAT_Grass": ("#a3bc66", 0.85),       # vegetation palette green
    "MAT_Ground": ("#89a550", 0.9),       # T01 ground tile
    "MAT_Bark": ("#8c5844", 0.85),        # autumn bark (hero #8a5645, turnaround #905a44)
    "MAT_Leaf_Gold": ("#f4b324", 0.8),    # autumn turnaround leaves, lit #fcc427 / shade #e18406
    "MAT_Leaf_Orange": ("#e58a12", 0.8),  # autumn lower/shade clumps (painted shade #e18406)
    "MAT_Bark_Dark": ("#6b3e2f", 0.85),   # pink tree bark (#60362a painted), lifted slightly
    "MAT_Leaf_Pink": ("#fca8d9", 0.8),    # pink tree mid tone (lit #fdbae5)
    "MAT_Leaf_PinkDeep": ("#fc78c4", 0.8),  # pink tree shade clumps: PINK_hero pink median (like autumn's orange)
    # tree variants (2026-11-09), sampled from the variant crops (p50 main / p25 shade)
    "MAT_Leaf_Tangerine": ("#fe7e2c", 0.8),   # EN_Tree_Autumn_02 main (AUTUMN_hero_orange p50)
    "MAT_Leaf_OrangeDeep": ("#f65c1a", 0.8),  # EN_Tree_Autumn_02 shade (p25)
    "MAT_Leaf_Red": ("#e44331", 0.8),         # EN_Tree_Autumn_03 main (AUTUMN_hero_red p50)
    "MAT_Leaf_RedDeep": ("#bd2726", 0.8),     # EN_Tree_Autumn_03 shade (p25)
    "MAT_Leaf_Purple": ("#c28fd8", 0.8),      # EN_Tree_Pink_03 main (PINK_hero_purple p50)
    "MAT_Leaf_PurpleDeep": ("#a865d0", 0.8),  # EN_Tree_Pink_03 shade (painted shade #cb67da darkened; inferred)
    "MAT_Gold": ("#eebf56", 0.35),        # CM01 gold line
    "MAT_Rune_Emissive": ("#7af8fb", 0.4),  # palette cyan
    # Winter Mountain edge (2026-11-09)
    "MAT_Crystal_Emissive": ("#2bd1fd", 0.25),  # C04/C05 crystal clusters p50 (#2bd1fd / #24dcfa)
    "MAT_Frost": ("#97a6cc", 0.7),              # frosted bushes (p25 #8893b8 .. p50 #acbeda): darker than p50 so lobes read on snow
    # props (2026-11-12, asset-standards-props.md §5), sampled from ref/crops/bucket_*.png
    "MAT_Wood": ("#8e5439", 0.85),       # bucket planks p50 (front #8a4e37, persp #92593e); rim reads lighter only from top light
    "MAT_Wood_Dark": ("#583c33", 0.9),   # bucket interior p50 (floor #563b32, wall in persp #5b3d34)
    "MAT_Wood_Cut": ("#db905e", 0.8),    # lighter cut-wood ring (bucket_top rim p25 #db905e; p50 #e89863)
    # kitchenware (2026-11-12), sampled from ref/crops/pot_*.png
    "MAT_Gem_Amber": ("#f2a861", 0.35),  # pot knob p50 (#f09f53 .. #f8b66f)
    "MAT_Leaf_Green": ("#838038", 0.8),  # pot vines lit p75 (p50 #6e6b43 reads too dark on grass)
    "MAT_Metal": ("#b7a6a5", 0.4),       # tongs arms p50 (knife blade lit #e4d2ce .. ladle bowl shade #8a767a)
    # drinks (2026-11-12), sampled from ref/Asset/drinks_4types.png.png (palette swatches / lit liquid), kept saturated
    "MAT_Liquid_Tea": ("#d8c439", 0.3),       # tea palette swatch 2 (liquid p75 #caaa22)
    "MAT_Liquid_Berry": ("#b4297a", 0.3),     # berry liquid lit p75 (palette #812653 is the shade)
    "MAT_Berry": ("#d33c5e", 0.5),            # berry palette swatch 1 (icon p50 #c03449)
    "MAT_Liquid_Honey": ("#fcac1c", 0.3),     # honey palette swatch 2
    "MAT_Liquid_Poison": ("#4f345e", 0.3),    # bad palette swatch 1 (dark purple)
    "MAT_Mushroom_Poison": ("#965fb8", 0.7),  # toxic mushroom icon cap p75
    "MAT_Mushroom_Stem": ("#f3e1d2", 0.8),    # toxic mushroom icon stem p50
    # rock kit (2026-11-17)
    "MAT_Moss": ("#a1a348", 0.9),             # lit moss on ref/crops/table_persp.png (green hue, s>0.4, v>0.55: p25)
    # storage cabinet (2026-11-19), ref/refAssetstorage_cabinet.png.png
    "MAT_Cabinet": ("#dabaa1", 0.85),         # palette swatch 1 (cream body / door panel)
    # overflowing bad drink (2026-11-19), ref/refAssetdrink_bad_overflow.png
    "MAT_Sludge_Purple": ("#93488a", 0.6),    # lit sludge p75 #984e77 (close-up), nudged to purple vs MAT_Liquid_Berry
    "MAT_Slime_Green": ("#b2c044", 0.35),     # slime p50 #bdae58, saturated + nudged greener vs MAT_Liquid_Tea
    "MAT_Rune_Poison_Emissive": ("#ea8dd4", 0.4),  # skull glow p50 (front view)
}

SNOW_UP = 0.6   # snow rule: faces whose normal z > SNOW_UP get MAT_Snow (no separate snow geometry)


def snow_rule(bm, base_index=0, snow_index=1, up=SNOW_UP, faces=None):
    """Assign snow to up-facing faces and base_index to the rest. Run on world-oriented, triangulated geometry."""
    bm.normal_update()
    n = 0
    for f in (faces if faces is not None else bm.faces):
        f.material_index = snow_index if f.normal.z > up else base_index
        n += f.material_index == snow_index
    return n


def add_rune(bm, z, size, mat_index, xs=(-0.04, 0.04), lift=0.02, apex=0.16, front=(0.0, -1.0, 0.0), flat=False):
    """MAT_Rune_Emissive signifier (props §2.1): a low diamond pyramid (4 tris) on the surface hit by rays cast
    from `front` toward the object at height z (or, for flat=True, a raised 2-tri diamond lying on an up-facing
    surface hit from above at xy = xs[0], z). Returns the new faces."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    if flat:
        x, y = xs
        loc, n, _, _ = tree.ray_cast(Vector((x, y, z + 50.0)), Vector((0, 0, -1)))
        n = Vector((0, 0, 1))
        up, side = Vector((0, 1, 0)), Vector((1, 0, 0))
    else:
        f = Vector(front)
        hits = [tree.ray_cast(Vector((x, 0, z)) + f * 50.0, -f) for x in xs]
        hits = [h for h in hits if h[0] is not None]
        loc = sum((h[0] for h in hits), Vector()) / len(hits)
        n = sum((h[1] for h in hits), Vector()).normalized()
        if n.dot(f) < 0:
            n = -n
        up = (Vector((0, 0, 1)) - n * n.z).normalized()
        side = n.cross(up).normalized()
    c = loc + n * lift
    base = [bm.verts.new(c + up * size / 2), bm.verts.new(c + side * size * 0.36),
            bm.verts.new(c - up * size / 2), bm.verts.new(c - side * size * 0.36)]
    faces = []
    if flat:
        faces.append(bm.faces.new(base))
    else:
        tip = bm.verts.new(c + n * size * apex)
        faces = [bm.faces.new((tip, base[i], base[(i + 1) % 4])) for i in range(4)]
    for fc in faces:
        fc.normal_update()
        if fc.normal.dot(n) < 0:
            fc.normal_flip()
        fc.material_index = mat_index
    return faces


def srgb(hexs):
    c = [int(hexs[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, 1.0)


def mat(name, emission_strength=0.0):
    hexs, rough = COLORS[name]
    m = L.material(name, srgb(hexs), roughness=rough)
    if emission_strength > 0:
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        key = "Emission Color" if "Emission Color" in bsdf.inputs else "Emission"
        bsdf.inputs[key].default_value = srgb(hexs)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return m


def prop_mats(names):
    """Material list for a prop from its material names; *_Emissive materials glow (strength 1.0)."""
    return [mat(n, emission_strength=1.0 if n.endswith("_Emissive") else 0.0) for n in names]


def set_phase(p):
    L.PHASE = p
    L.OWNER_TAG = "phase:" + p


def cleanup(bm, triangulate=True):
    loose_e = [e for e in bm.edges if not e.link_faces]
    if loose_e:
        bmesh.ops.delete(bm, geom=loose_e, context="EDGES")
    loose_v = [v for v in bm.verts if not v.link_edges]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    bm.normal_update()
    if triangulate:
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = False


def pivot_bottom_centre(bm, xy_centre=None):
    """Move geometry so the XY bbox centre (or the given xy point) is at the origin and min z = 0."""
    zs = [v.co.z for v in bm.verts]
    if xy_centre is None:
        xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]
        xy_centre = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(-xy_centre[0], -xy_centre[1], -min(zs)))


def finish(name, bm, materials, uv="smart", collection="LOW"):
    ob = L.new_mesh_object(name, bm, collection)
    for m in materials:
        ob.data.materials.append(m)
    if uv == "smart":
        L.smart_uv(ob, angle=40.0, margin=0.01, seams_from_sharp=False)
    d = ob.dimensions
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    L.log("%s dims W %.3f D %.3f H %.3f  tris %d" % (name, d.x, d.y, d.z, tris))
    return ob


def run(phase, build_fn):
    p = argparse.ArgumentParser()
    p.add_argument("--master", required=True)
    p.add_argument("--stage", default="low")
    p.add_argument("--target-height", type=float, default=None, help="updates scene target_height_m (manifest)")
    a = p.parse_args(L.argv_after_dashes())
    L.open_master(a.master)
    if a.target_height is not None:
        bpy.context.scene["target_height_m"] = a.target_height
    set_phase(phase + "_" + a.stage)
    L.clear_owned()
    if a.stage == "low":
        # the low stage replaces any blockout objects
        for o in [o for o in bpy.data.objects if str(o.get("owner", "")).startswith("phase:" + phase + "_")]:
            bpy.data.objects.remove(o, do_unlink=True)
    build_fn(a.stage)
    L.save_master(a.master)
    L.log("saved", a.master)
