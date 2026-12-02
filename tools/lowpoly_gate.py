"""Low-poly FBX gate: import into an empty scene, measure in Unity terms, PASS/FAIL.
blender --background --python tools/lowpoly_gate.py -- --fbx output/FBX/EN_Tree_Autumn.fbx \
  --size 4.66 8.73 5.31 --tris 1500 --pivot bottom-center
Unity W = Blender X, Unity H = Blender Z (visible part above y=0), Unity D = Blender Y. 0 skips an axis.
PR_ files (name from the FBX filename): targets come from PROPS / PROP_UNIT in tools/props_common.py
(asset-standards-props.md §6/§8); explicit --size/--tris/--pivot override. EN_ and other names: unchanged."""
import bpy, sys, os, json, argparse
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--fbx", required=True)
p.add_argument("--size", nargs=3, type=float, default=None, metavar=("W", "H", "D"))   # None -> [0, 0, 0] below
p.add_argument("--tol", type=float, default=0.03)
p.add_argument("--tris", type=int, default=None)                                       # None -> 0 below
p.add_argument("--pivot", choices=["bottom-center", "bottom-corner", "none"], default=None)  # None -> bottom-center
p.add_argument("--mat-prefix", default="MAT_")
p.add_argument("--flat", action="store_true", help="ground plane: require zero height")
p.add_argument("--kit", action="store_true",
               help="kit FBX (props §7.1): gate EACH object against its own PROPS row, one KITROW line per object")
p.add_argument("--assembled", action="store_true",
               help="with --kit: assembled station (parts in place, e.g. door on the body, contents on shelves): "
                    "skips the kit-row checks (no overlap along X, every part on y = 0); per-object checks unchanged")
a = p.parse_args(argv)

FLAT_TOP_TOL = 0.005   # m: all top-surface vertices of a flat_top station must lie within this


def top_surface(objs, dg):
    """Up-facing faces (normal z > 0.99) in the top 10 % of the objects' height: (spread, mean z, n verts)."""
    zs_all, polys = [], []
    for o in objs:
        eo = o.evaluated_get(dg); m = eo.to_mesh()
        mw, nm = o.matrix_world, o.matrix_world.to_3x3()
        wz = [(mw @ v.co).z for v in m.vertices]
        zs_all += wz
        for f in m.polygons:
            n = (nm @ f.normal).normalized()
            if n.z > 0.99:
                polys.append([wz[i] for i in f.vertices])
        eo.to_mesh_clear()
    lo, hi = min(zs_all), max(zs_all)
    cut = hi - 0.10 * (hi - lo)
    top = [z for zs in polys if sum(zs) / len(zs) >= cut for z in zs]
    if not top:
        return None, None, 0
    return max(top) - min(top), sum(top) / len(top), len(top)


def gate_kit():
    """Kit mode: separate branch, exits on its own; the single-file path below is not touched by it."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import props_common as PC
    import env_common as EC                           # EN_ objects in a kit (e.g. the rock kit)
    U, tol = PC.PROP_UNIT, a.tol
    ground_tol = 0.01 * U

    def done(summary, code):
        print("LOWPOLY_GATE_KIT " + json.dumps(summary, ensure_ascii=False)); sys.exit(code)

    if not os.path.exists(a.fbx):
        done({"file": a.fbx, "result": "FAIL", "fails": ["no FBX at this path"]}, 1)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=a.fbx)
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not objs:
        done({"file": a.fbx, "result": "FAIL", "fails": ["no mesh in file"]}, 1)
    rows = []
    for o in objs:
        eo = o.evaluated_get(dg); m = eo.to_mesh()
        org = o.matrix_world.translation.copy()
        wp = [o.matrix_world @ v.co for v in m.vertices]
        m.calc_loop_triangles(); tris = len(m.loop_triangles)
        smooth = sum(1 for f in m.polygons if f.use_smooth)
        mats = sorted({s.material.name for s in o.material_slots if s.material})
        eo.to_mesh_clear()
        wmn = Vector([min(v[i] for v in wp) for i in range(3)])
        wmx = Vector([max(v[i] for v in wp) for i in range(3)])
        mn, mx = wmn - org, wmx - org                 # relative to the object's own pivot
        W, D, H = mx.x - mn.x, mx.y - mn.y, mx.z - mn.z
        fails, warns, target = [], [], "-"
        env = o.name.startswith("EN_")
        key, e = EC.lookup(o.name) if env else PC.lookup(o.name)
        row = {"object": o.name, "key": key, "W": round(W, 3), "H": round(H, 3), "D": round(D, 3), "tris": tris,
               "materials": mats, "x": [round(wmn.x, 3), round(wmx.x, 3)], "_wminz": wmn.z}
        sink = (e or {}).get("sink", 0.0) or (e or {}).get("sink_m", 0.0)   # truthy = sunk row (fraction or metres)
        if e is None:
            fails.append("no row in tools/env_common.py ENV" if env else "no row in tools/props_common.py PROPS")
        else:
            def near(label, got, want):
                if abs(got - want) / want > tol:
                    fails.append(f"{label} {got:.3f} vs target {want:.3f} ({(got / want - 1) * 100:+.1f}%)")
            s = e["size"]
            if s is None:
                warns.append(f"size not set ({e.get('size_text', 'TBD')}): not checked")
            elif s[0] == "footprint":
                fw, fd = PC.footprint_m(*s[1])
                target = f"W {fw:.3f}" + (f" D {fd:.3f}" if fd is not None else "")
                near("W", W, fw)
                if fd is not None:
                    near("D", D, fd)
            elif s[0] == "length_cell":
                want = s[1] * PC.CELL_W * PC.HELD_SCALE
                target = f"length {want:.3f}"
                near("length", max(W, D, H), want)
            elif s[0] == "height_cell":
                lo, hi = s[1] if isinstance(s[1], tuple) else (s[1], s[1])
                lo, hi = PC.held_height(lo), PC.held_height(hi)
                target = f"height {lo:.3f}" + (f"..{hi:.3f}" if hi != lo else "")
                if not lo * (1 - tol) <= H <= hi * (1 + tol):
                    fails.append(f"height {H:.3f} outside {lo:.3f}..{hi:.3f}")
            elif s[0] == "wh_m":                      # EN rows: width = max(W, D), visible height above y = 0
                tw, th = s[1]
                target = f"width {tw:.3f} H {th:.3f}"
                near("width", max(W, D), tw)
                near("visible H", mx.z, th)
            elif s[0] == "max_m":                     # EN rows: largest dim in metres (full height incl. sink)
                target = f"max dim {s[1]:.3f}"
                near("max dim", max(W, D, H), s[1])
            elif s[0] == "dims":
                target = "W×H×D " + " × ".join(f"{r * U:.3f}" for r in s[1])
                for lab, got, r in zip("WHD", (W, H, D), s[1]):
                    near(lab, got, r * U)
            else:                                     # length / height / max in PROP_UNIT (decor)
                kind, v = s
                got = H if kind == "height" else max(W, D, H)
                lo, hi = v if isinstance(v, tuple) else (v, v)
                target = f"{kind} {lo * U:.3f}..{hi * U:.3f}"
                if not lo * U * (1 - tol) <= got <= hi * U * (1 + tol):
                    fails.append(f"{kind} {got:.3f} outside {lo * U:.3f}..{hi * U:.3f}")
            row.update(budget=e["tris"], tris_with=e.get("tris_with"), pivot=e["pivot"] or "TBD")
            if e["tris"] is not None and not e.get("tris_with") and tris > e["tris"]:
                pass                                  # budgets are judged after grouping (below)
            if e["pivot"] == "bottom-center":
                cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
                if abs(cx) > 0.05 * max(W, 1e-6) or abs(cy) > 0.05 * max(D, 1e-6):
                    fails.append(f"pivot not bottom-center: bbox centre offset ({cx:.3f}, {cy:.3f})")
                if sink:                              # sunk rows: sink x largest dim (or sink_m metres) below the pivot
                    want = -e["sink_m"] if e.get("sink_m") else -sink * max(W, D, H)
                    row["sunk"] = round(-mn.z, 4)
                    if abs(mn.z - want) > 0.25 * abs(want):
                        fails.append(f"sink {-mn.z:.4f} vs target {-want:.4f}")
                elif abs(mn.z) > ground_tol:
                    fails.append(f"pivot not at the bottom: min y {mn.z:.3f}")
            elif e["pivot"] == "grip":
                if not (mn.x < 0 < mx.x and mn.y < 0 < mx.y and mn.z < 0 < mx.z):
                    fails.append("grip pivot outside the item bbox")
                if H < max(W, D):
                    fails.append(f"long axis not +Y: Y extent {H:.3f} < max(W, D) {max(W, D):.3f}")
            elif e["pivot"] == "hinge":               # door: origin on the left vertical edge, at the bottom
                hx = abs(mn.x)                        # distance from the origin to the door's left edge
                row["hinge"] = {"edge_dx": round(hx, 4), "bottom_dz": round(mn.z, 4),
                                "y_range": [round(mn.y, 3), round(mx.y, 3)]}
                if hx > 0.02 * max(W, 1e-6):
                    fails.append(f"hinge pivot not on the left edge: {hx:.3f} m from it")
                if mx.x <= 0.5 * W:
                    fails.append("door does not extend to +X from its hinge")
                if abs(mn.z) > ground_tol:
                    fails.append(f"hinge pivot not at the door bottom: min y {mn.z:.3f}")
                if not (mn.y - 1e-4 <= 0 <= mx.y + 1e-4):
                    fails.append(f"hinge pivot outside the door thickness: {mn.y:.3f}..{mx.y:.3f}")
            elif e["pivot"] == "base-center":
                if abs(mn.z) > ground_tol:
                    fails.append(f"pivot not at the bottom: min y {mn.z:.3f}")
                if not (mn.x < 0 < mx.x and mn.y < 0 < mx.y):
                    fails.append("base pivot outside the item footprint")
                if H < max(W, D):
                    fails.append(f"long axis not +Y: Y extent {H:.3f} < max(W, D) {max(W, D):.3f}")
            else:
                warns.append(f"pivot {e['pivot'] or 'TBD'}: not checked")
            if e.get("height"):
                near("height", H, e["height"])
            if e.get("hw"):                           # proportion: visible height (above y = 0) / W
                row["hw"] = round(mx.z / W, 3)
                if abs(mx.z / W - e["hw"]) > EC.HW_TOL:
                    fails.append(f"H/W {mx.z / W:.3f} vs {e['hw']} (±{EC.HW_TOL})")
            if e.get("flat_top"):
                spread, top_z, nv = top_surface([o], dg)
                row["top_y"] = None if top_z is None else round(top_z - org.z, 4)
                if spread is None or spread > FLAT_TOP_TOL:
                    fails.append(f"top not flat: spread {spread} > {FLAT_TOP_TOL}")
            if e["slots"] is not None and len(mats) > e["slots"]:
                fails.append(f"materials {len(mats)} > slot limit {e['slots']}")
        bad = [x for x in mats if not x.startswith(a.mat_prefix)]
        if bad:
            fails.append(f"material names without {a.mat_prefix}: {bad}")
        if sink:
            if abs(org.z) > 1e-4:
                fails.append(f"pivot not on y = 0: origin y {org.z:.4f}")
        elif a.assembled:                             # assembled station: parts sit where they belong
            pass
        elif abs(wmn.z) > ground_tol:
            fails.append(f"not resting on y = 0: lowest point {wmn.z:.3f}")
        if any(abs(sc - 1) > 1e-3 for sc in o.matrix_world.to_scale()):
            warns.append("scale not 1 (transforms not applied?)")
        if smooth:
            warns.append(f"{smooth} smooth-shaded faces")
        row.update(target=target, fails=fails, warns=warns)
        rows.append(row)

    # tri budgets, with "tris_with" members added to their owner's count
    by = {r["object"]: r for r in rows}
    for r in rows:
        if r.get("budget") is None and r.get("tris_with"):
            r["tris_note"] = "counted in " + r["tris_with"]
            if r["tris_with"] not in by:
                r["fails"].append(f"budget owner {r['tris_with']} missing from the kit")
    for r in rows:
        if r.get("budget") is not None:
            grp = r["tris"] + sum(x["tris"] for x in rows if x.get("tris_with") == r["object"] and x.get("budget") is None)
            r["tris_counted"] = grp
            if grp > r["budget"]:
                r["fails"].append(f"tris {grp} > budget {r['budget']}")
    # kit level: row along X without overlap, one shared material set
    kit_fails = []
    rows.sort(key=lambda r: r["x"][0])
    for p_, n_ in zip(rows, rows[1:]):
        if not a.assembled and n_["x"][0] < p_["x"][1]:
            kit_fails.append(f"{p_['object']} and {n_['object']} overlap along X")
    kit_mats = sorted({x for r in rows for x in r["materials"]})
    if len(kit_mats) > PC.KIT_MAX_MATERIALS:
        kit_fails.append(f"kit materials {len(kit_mats)} > {PC.KIT_MAX_MATERIALS}")
    names = [r["object"] for r in rows]
    if len(set(names)) != len(names):
        kit_fails.append("duplicate object names")
    for r in rows:
        r.pop("_wminz", None)
        r["result"] = "FAIL" if r["fails"] else "PASS"
        print("KITROW " + json.dumps(r, ensure_ascii=False))
    bad_rows = [r["object"] for r in rows if r["fails"]]
    res = "FAIL" if (bad_rows or kit_fails) else "PASS"
    done({"file": a.fbx, "result": res, "objects": len(rows), "total_tris": sum(r["tris"] for r in rows),
          "materials": kit_mats, "failed_objects": bad_rows, "fails": kit_fails,
          "held_scale": PC.HELD_SCALE}, 1 if res == "FAIL" else 0)


if a.kit:
    gate_kit()

# ---- PR_ props: fill unset args from tools/props_common.py (only runs for PR_ names) ----
name = os.path.splitext(os.path.basename(a.fbx))[0]
pr, pre_fails, pr_warns, size_from_cli = None, [], [], a.size is not None
if name.startswith("PR_"):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import props_common as PC
    key, e = PC.lookup(name)
    if e is None:
        pre_fails.append(f"no target for {name} in tools/props_common.py PROPS (exact / wildcard / variant-stripped)")
    else:
        pr = {"key": key, "prop_unit": PC.PROP_UNIT, "size": e["size"], "slots": e["slots"]}
        if not size_from_cli:
            if e["size"] is None:
                pr_warns.append(f"size TBD for {key} ({e.get('size_text', '')}): not checked")
            elif e["size"][0] == "dims":
                a.size = [round(r * PC.PROP_UNIT, 6) for r in e["size"][1]]
            elif e["size"][0] == "footprint":            # stations: W/D from the cell, H follows the silhouette
                fw, fd = PC.footprint_m(*e["size"][1])
                a.size = [round(fw, 6), 0, round(fd, 6) if fd is not None else 0]   # fd None: long side only
        if a.tris is None:
            a.tris = e["tris"]
        if a.pivot is None:
            if e["pivot"] == "bottom-center":
                a.pivot = "bottom-center"
            elif e["pivot"] == "grip":                   # held item: checked in the PR_ block below
                a.pivot = "none"
                pr["grip"] = True
            elif e["pivot"] == "base-center":            # mug-like: checked in the PR_ block below
                a.pivot = "none"
                pr["base"] = True
            else:
                a.pivot = "none"
                pr_warns.append(f"pivot {e['pivot'] or 'TBD'} for {key}: not checked")
        if e["slots"] is None:
            pr_warns.append(f"material slot limit TBD for {key}: not checked")
        if "_Dressed" in name:
            pr_warns.append("_Dressed decor contact/penetration check not implemented")
if a.size is None:
    a.size = [0, 0, 0]
if a.tris is None:
    a.tris = 0
if a.pivot is None:
    a.pivot = "bottom-center"
if not os.path.exists(a.fbx):
    pre_fails.append("no FBX at this path")
if pre_fails:
    out = {"file": a.fbx, "result": "FAIL", "fails": pre_fails, "warns": pr_warns}
    if name.startswith("PR_"):
        out["prop"] = pr
    print("LOWPOLY_GATE " + json.dumps(out, ensure_ascii=False)); sys.exit(1)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=a.fbx)
dg = bpy.context.evaluated_depsgraph_get()
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
fails, warns = [], []
if not meshes:
    fails.append("no mesh in file")
    print(json.dumps({"file": a.fbx, "result": "FAIL", "fails": fails})); sys.exit(1)

pts, tris, mats, smooth = [], 0, set(), 0
for o in meshes:
    eo = o.evaluated_get(dg); m = eo.to_mesh()
    pts += [o.matrix_world @ v.co for v in m.vertices]
    m.calc_loop_triangles(); tris += len(m.loop_triangles)
    smooth += sum(1 for f in m.polygons if f.use_smooth)
    mats |= {s.material.name for s in o.material_slots if s.material}
    if any(abs(s - 1) > 1e-3 for s in o.matrix_world.to_scale()):
        warns.append(f"{o.name}: scale {tuple(round(s, 4) for s in o.matrix_world.to_scale())} (transforms not applied?)")
    eo.to_mesh_clear()

mn = Vector([min(v[i] for v in pts) for i in range(3)])
mx = Vector([max(v[i] for v in pts) for i in range(3)])
W, D = mx.x - mn.x, mx.y - mn.y
H = mx.z - max(mn.z, 0.0)          # visible height; buried bottoms allowed
measured = {"W": round(W, 3), "H": round(H, 3), "D": round(D, 3),
            "buried": round(max(-mn.z, 0), 3), "min_z": round(mn.z, 4)}

for name, got, want in zip("WHD", (W, H, D), a.size):
    if want > 0 and abs(got - want) / want > a.tol:
        fails.append(f"{name} {got:.3f} vs target {want:.3f} ({(got / want - 1) * 100:+.1f}%)")
if a.flat and (mx.z - mn.z) > 1e-3:
    fails.append(f"ground not flat: z range {mx.z - mn.z:.4f}")
if a.tris and tris > a.tris:
    fails.append(f"tris {tris} > budget {a.tris}")
if mn.z > 0.01 * max(H, 1e-6):
    fails.append(f"floating: lowest point {mn.z:.3f} above pivot/ground")
if a.pivot == "bottom-center":
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    if abs(cx) > 0.05 * max(W, 1e-6) or abs(cy) > 0.05 * max(D, 1e-6):
        fails.append(f"pivot not bottom-center: bbox center offset ({cx:.3f}, {cy:.3f})")
elif a.pivot == "bottom-corner":
    if abs(min(mn.x, 0)) > 0.05 * W or abs(min(mn.y, 0)) > 0.05 * D:
        warns.append(f"pivot not at start corner: bbox min ({mn.x:.3f}, {mn.y:.3f})")
bad = sorted(m for m in mats if not m.startswith(a.mat_prefix))
if bad:
    fails.append(f"material names without {a.mat_prefix}: {bad}")
if smooth and not (pr and PC.PROPS[pr["key"]].get("shading") in ("smooth", "hybrid")):
    warns.append(f"{smooth} smooth-shaded faces (expected flat shading)")

# ---- PR_-only checks (asset-standards-props.md §8) ----
if pr:
    U = pr["prop_unit"]
    s = pr["size"]
    if s and s[0] not in ("dims", "footprint") and not size_from_cli:   # length / height / max: value or range, ±tol
        kind, v = s
        full_h = mx.z - mn.z                                 # held items extend below their grip pivot
        got = H if kind == "height" else (full_h if kind == "height_cell" else max(W, full_h, D))
        unit = PC.CELL_W * PC.HELD_SCALE if kind in ("length_cell", "height_cell") else U
        lo, hi = v if isinstance(v, tuple) else (v, v)
        lo, hi = lo * unit * (1 - a.tol), hi * unit * (1 + a.tol)
        if not lo <= got <= hi:
            fails.append(f"{kind} {got:.3f} outside {lo:.3f}..{hi:.3f}")
    if a.pivot == "bottom-center" and abs(mn.z) > 0.01 * U:  # props sit on y = 0: not floating, not buried
        fails.append(f"min y {mn.z:.3f} not on ground (tol {0.01 * U:.3f})")
    if pr.get("grip"):                                       # origin inside the item, long axis = Unity +Y
        full_h = mx.z - mn.z
        if not (mn.x < 0 < mx.x and mn.y < 0 < mx.y and mn.z < 0 < mx.z):
            fails.append(f"grip pivot outside the item bbox: min {tuple(round(c, 3) for c in mn)} max {tuple(round(c, 3) for c in mx)}")
        if full_h < max(W, D):
            fails.append(f"long axis not +Y: Y extent {full_h:.3f} < max(W, D) {max(W, D):.3f}")
    if pr.get("base"):                                       # on the ground, origin inside the footprint
        if abs(mn.z) > 0.01 * U:
            fails.append(f"min y {mn.z:.3f} not on ground (tol {0.01 * U:.3f})")
        if not (mn.x < 0 < mx.x and mn.y < 0 < mx.y):
            fails.append("base pivot outside the item footprint")
    e_row = PC.PROPS[pr["key"]]
    if e_row.get("height") and not size_from_cli:            # exact station height (e.g. TABLE_H)
        hh = e_row["height"]
        pr["height_target"] = round(hh, 4)
        if abs(H - hh) / hh > a.tol:
            fails.append(f"height {H:.3f} vs target {hh:.3f} ({(H / hh - 1) * 100:+.1f}%)")
    if e_row.get("flat_top"):                                # placement surface: flat and level
        spread, top_z, nv = top_surface(meshes, dg)
        measured["top_y"] = None if top_z is None else round(top_z, 4)
        measured["top_spread"] = None if spread is None else round(spread, 5)
        measured["top_verts"] = nv
        if spread is None or spread > FLAT_TOP_TOL:
            fails.append(f"top not flat: spread {spread} > {FLAT_TOP_TOL} m")
    if pr["slots"] is not None and len(mats) > pr["slots"]:
        fails.append(f"materials {len(mats)} > slot limit {pr['slots']}")
    warns += pr_warns

res = "FAIL" if fails else "PASS"
out = {"file": a.fbx, "result": res, "measured": measured, "target": dict(zip("WHD", a.size)),
       "tris": tris, "materials": sorted(mats), "fails": fails, "warns": warns}
if pr:
    out["prop"] = pr
print("LOWPOLY_GATE " + json.dumps(out, ensure_ascii=False))
sys.exit(1 if fails else 0)
