"""Import each delivered FBX into an empty scene and compare its world bounding box with the scene targets.
Reports in Unity terms: W = Unity X, H = Unity Y, D = Unity Z (after FBX import Blender is Z up again:
W = Blender X extent, H = Blender Z extent, D = Blender Y extent). FAIL when any targeted axis is off by > 3%.
  blender -b --factory-startup --python tools/bbox_check.py -- [--assets A,B,...] [--json out.json]
"""
import bpy, sys, os, json, argparse
from mathutils import Vector

ROOT = r"C:\1h-barry\机器坏人的program\SandBox"
FBX = os.path.join(ROOT, "output", "FBX")
TOL = 0.03
# scene targets 2026-11-06 (Unity units); None = not targeted
TARGETS = {
    "EN_Ground_Center":  dict(W=40.08, H=None, D=45.50),
    "EN_Tree_Autumn":    dict(W=4.66, H=8.73, D=5.31),
    "EN_Tree_Pink":      dict(W=None, H=9.0, D=None),
    "EN_Cliff_Mountain": dict(W=4.3, H=4.2, D=2.2),
    "EN_Rune_Center":    dict(W=13.0, H=None, D=None),
    "EN_Rock_Winter":    dict(W=4.2, H=2.8, D=None),
    # tree variants (2026-11-09): heights derived from the sheet (painted height relative to the panel's hero tree)
    "EN_Tree_Autumn_02": dict(W=None, H=8.50, D=None),
    "EN_Tree_Autumn_03": dict(W=None, H=6.90, D=None),
    "EN_Tree_Pink_02":   dict(W=None, H=8.10, D=None),
    "EN_Tree_Pink_03":   dict(W=None, H=6.90, D=None),
}

# Winter Mountain edge (2026-11-09): targets = authored W/H/D written by tools/split_winter.py (checks the export
# kept the composed size; chunk pivots are at the bottom-start corner, so only extents are compared)
_wt = os.path.join(ROOT, "output", "winter_targets.json")
if os.path.exists(_wt):
    for _n, _t in json.load(open(_wt)).items():
        TARGETS[_n] = dict(W=_t["W"], H=_t["H"], D=_t["D"])

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--assets", default=",".join(TARGETS))
p.add_argument("--json", default=os.path.join(ROOT, "output", "bbox_check.json"))
a = p.parse_args(argv)

rows, fails = [], 0
for name in a.assets.split(","):
    path = os.path.join(FBX, name + ".fbx")
    if not os.path.exists(path):
        rows.append(dict(asset=name, status="MISSING")); fails += 1; continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    pts = [ob.matrix_world @ v.co for ob in bpy.context.scene.objects if ob.type == "MESH" for v in ob.data.vertices]
    lo = Vector((min(q.x for q in pts), min(q.y for q in pts), min(q.z for q in pts)))
    hi = Vector((max(q.x for q in pts), max(q.y for q in pts), max(q.z for q in pts)))
    got = dict(W=hi.x - lo.x, H=hi.z - lo.z, D=hi.y - lo.y)
    t = TARGETS.get(name, {})
    row = dict(asset=name, got={k: round(v, 3) for k, v in got.items()}, target=t, ymin=round(lo.z, 4), ymax=round(hi.z, 4),
               err={}, status="PASS")
    for k, tv in t.items():
        if tv:
            e = (got[k] - tv) / tv
            row["err"][k] = round(e * 100, 1)
            if abs(e) > TOL:
                row["status"] = "FAIL"
    if row["status"] == "FAIL":
        fails += 1
    rows.append(row)

def cell(r, k):
    t = r["target"].get(k)
    g = r["got"][k]
    return ("%7.3f / %-6s %+5.1f%%" % (g, t, r["err"][k])) if t else ("%7.3f / %-6s %6s" % (g, "-", ""))

print("BBOX %-18s | %-23s | %-23s | %-23s | %-15s | %s" % ("asset", "W (X) got/target err", "H (Y) got/target err",
                                                         "D (Z) got/target err", "Unity y min/max", "result"))
for r in rows:
    if r.get("status") == "MISSING":
        print("BBOX %-18s | MISSING" % r["asset"]); continue
    print("BBOX %-18s | %s | %s | %s | %6.3f / %6.3f | %s" % (r["asset"], cell(r, "W"), cell(r, "H"), cell(r, "D"),
                                                          r["ymin"], r["ymax"], r["status"]))
print("BBOX fails=%d tolerance=%d%%" % (fails, TOL * 100))
json.dump(rows, open(a.json, "w"), indent=2)
