"""Winter Mountain generators (2026-11-09). Every piece is faceted and flat-shaded, with no bevels, and lives in a bmesh in WORLD
orientation. Snow comes from batch_common.snow_rule (normal z > 0.6 -> MAT_Snow), never from extra geometry.
Material slots per piece: 0 = MAT_Stone (or MAT_Bark_Dark / MAT_Frost), 1 = MAT_Snow, 2 = emissive (crystal / rune).
Sizes are metres (= Unity units). Facets ~0.4-0.9 m on the big masses, matching the rescaled batch.
"""
import math, random
import bmesh
from mathutils import Vector, Matrix

TAU = math.tau

# ring profiles: (z fraction, radius fraction, points)
R_ROCK = [(0.0, 0.95, 9), (0.14, 1.0, 9), (0.38, 0.92, 8), (0.58, 0.78, 7), (0.76, 0.66, 6), (0.88, 0.56, 5), (1.0, 0.32, 3)]  # R03
R_BOULDER = [(0.0, 0.97, 8), (0.20, 1.0, 8), (0.46, 0.90, 7), (0.66, 0.72, 6), (0.84, 0.52, 5), (1.0, 0.24, 3)]  # SB02
R_PEBBLE = [(0.0, 0.92, 7), (0.25, 1.0, 7), (0.62, 0.72, 5), (0.86, 0.42, 3), (1.0, 0.12, 1)]  # P02
R_SMALL = [(0.0, 0.92, 6), (0.30, 1.0, 5), (0.72, 0.60, 4), (1.0, 0.18, 1)]
R_TIER = [(0.0, 0.96, 9), (0.25, 1.0, 9), (0.55, 0.94, 8), (0.80, 0.82, 7), (0.93, 0.62, 6), (1.0, 0.30, 4)]  # mesa tier, snow shelf on top
R_CAP = [(0.0, 0.96, 7), (0.30, 1.0, 6), (0.60, 0.78, 5), (0.82, 0.46, 4), (1.0, 0.10, 2)]  # pointed peak cap
R_CRAG = [(0.0, 0.96, 7), (0.30, 1.0, 7), (0.62, 0.90, 6), (0.85, 0.70, 5), (1.0, 0.34, 3)]  # crisp ridge tier, snow shelf on top
R_RUNE = [(0.0, 0.95, 8), (0.15, 1.0, 8), (0.45, 0.96, 7), (0.72, 0.84, 6), (0.88, 0.62, 5), (1.0, 0.26, 3)]  # RS03 tall stone
R_BLOB = [(0.0, 0.80, 6), (0.35, 1.0, 6), (0.75, 0.74, 5), (1.0, 0.22, 1)]  # frosted bush lobes


def ring_points(rnd, rx, ry, h, rings, zb=0.0, peak=(0.0, 0.0), jit=(0.30, 0.10, 0.04)):
    """Points for a convex hull centred at the origin: rx along local X, ry along local Y, from z = zb to zb + h."""
    pts = []
    for zf, rf, n in rings:
        k = zf ** 1.5
        ox, oy = peak[0] * k, peak[1] * k
        z0 = zb + zf * h
        if n == 1:
            pts.append(Vector((ox, oy, z0)))
            continue
        off, step = rnd.uniform(0, TAU), TAU / n
        for i in range(n):
            a = off + (i + rnd.uniform(-jit[0], jit[0])) * step
            rr = rf * (1 + rnd.uniform(-jit[1], jit[1]))
            z = z0 if zf == 0.0 else zb + zf * h * (1 + rnd.uniform(-jit[2], jit[2]))
            pts.append(Vector((ox + math.cos(a) * rx * rr, oy + math.sin(a) * ry * rr, min(z, zb + h))))
    return pts


def hull(bm, pts, mi=0):
    """Convex hull of pts added to bm (copied vertex by vertex). Returns the new faces."""
    tmp = bmesh.new()
    vs = [tmp.verts.new(p) for p in pts]
    res = bmesh.ops.convex_hull(tmp, input=vs, use_existing_faces=False)
    junk = list({g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(tmp, geom=junk, context="VERTS")
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    vmap = {v: bm.verts.new(v.co) for v in tmp.verts}
    out = []
    for f in tmp.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mi
        out.append(nf)
    tmp.free()
    return out


def place(pts, at, rot_deg=0.0):
    """Rotate local points about Z and move them to world position `at` (x, y)."""
    m = Matrix.Rotation(math.radians(rot_deg), 3, "Z")
    return [m @ p + Vector((at[0], at[1], 0.0)) for p in pts]


# ---------------------------------------------------------------- stones
def stone(bm, at, rx, ry, h, rings=R_ROCK, seed=0, rot=0.0, peak=None, zb=0.0):
    rnd = random.Random(seed)
    pk = peak if peak is not None else (rnd.uniform(-0.12, 0.12) * rx, rnd.uniform(-0.12, 0.12) * ry)
    return hull(bm, place(ring_points(rnd, rx, ry, h, rings, zb=zb, peak=pk), at, rot))


def peak_mass(bm, at, H, ru, rd, seed, rot=0.0, tiers=3):
    """Ridge peak = stacked interpenetrating hulls: wide base tier, mid tier, pointed cap. Each tier top is a snow shelf.
    ru = half length along the edge (world Y), rd = half depth (world X)."""
    rnd = random.Random(seed)
    lean = (rnd.uniform(-0.35, 0.35) * rd, rnd.uniform(-0.45, 0.45) * ru)
    j = lambda v, f=0.12: v * (1 + rnd.uniform(-f, f))   # per-peak variation so no two peaks share a profile
    spec = [(0.00, j(0.48), 1.00, R_CRAG), (j(0.34), j(0.40), j(0.66), R_CRAG), (j(0.60, 0.06), 0.0, j(0.42), R_CAP)][:tiers]
    spec[-1] = (spec[-1][0], 1.0 - spec[-1][0], spec[-1][2], spec[-1][3]) if tiers == 3 else spec[-1]
    if tiers == 2:
        spec = [(0.00, 0.62, 1.00, R_TIER), (0.45, 0.55, 0.60, R_CAP)]
    faces = []
    for i, (zb, hf, rf, rings) in enumerate(spec):
        off = (lean[0] * zb, lean[1] * zb)
        pts = ring_points(rnd, rd * rf, ru * rf, H * hf, rings, zb=H * zb, jit=(0.40, 0.16, 0.06))
        pts = [p + Vector((off[0], off[1], 0)) for p in pts]
        faces += hull(bm, place(pts, at, rot))
    return faces


def debris(bm, at, size, seed, n=None):
    """P02/P03 pile: one stone plus 2-5 satellites around it. size = height of the main stone."""
    rnd = random.Random(seed)
    n = n if n is not None else rnd.randint(3, 6)
    faces = stone(bm, at, size * 0.62, size * 0.52, size, R_PEBBLE, seed * 7 + 1, rnd.uniform(0, 360))
    for k in range(n - 1):
        a = rnd.uniform(0, TAU)
        d = size * rnd.uniform(0.75, 1.35)
        s = size * rnd.uniform(0.28, 0.62)
        p = (at[0] + math.cos(a) * d, at[1] + math.sin(a) * d)
        faces += stone(bm, p, s * 0.66, s * 0.55, s, R_SMALL, seed * 7 + 3 + k, rnd.uniform(0, 360))
    return faces


# ---------------------------------------------------------------- cliff block (EN_Cliff_Mountain algorithm, snow top)
def cliff_block(bm, fx, fy, top, seed, s=3.5, at=(0.0, 0.0), rot=0.0, facet=0.72):
    """MC01/MC02 cliff chunk: faceted perimeter columns jittered INWARD from the fx x fy footprint, a stone rim just
    below the top, an inner top ring and a centre vertex. Slots: snow rule decides (rim slope -> snow lip on top).
    s = design-to-scene scale for insets (3.5 = approved EN_Cliff_Mountain), facet = target column width in m."""
    rnd = random.Random(seed)
    hx, hy = fx / 2, fy / 2
    nl, ns = max(3, round(fx / facet)), max(2, round(fy / facet))
    pts = []
    corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    for k, n in enumerate([nl, ns, nl, ns]):
        a, b = corners[k], corners[(k + 1) % 4]
        for i in range(n):
            t = i / n
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    nrm, corner = [], []
    for (x, y) in pts:
        nx = 1 if x >= hx - 1e-6 else -1 if x <= -hx + 1e-6 else 0
        ny = 1 if y >= hy - 1e-6 else -1 if y <= -hy + 1e-6 else 0
        nrm.append(Vector((nx, ny, 0)).normalized())
        corner.append(nx != 0 and ny != 0)
    n = len(pts)
    col = [rnd.uniform(0.0, 0.07 * s) for _ in range(n)]
    cap = 0.06 * s                                    # rim sits this far below the top (snow lip slope)
    zr = top - cap
    side = [(0.0, 0.010), (0.27, 0.045), (0.55, 0.030), (0.80, 0.050)]   # (z fraction of rim height, mean inset / s) MC02
    lv = []
    last_d = [0.0] * n
    def ring_at(z, d_of):
        return [Vector((pts[i][0] - nrm[i].x * d_of(i), pts[i][1] - nrm[i].y * d_of(i), z(i))) for i in range(n)]
    for zf, ins in side:
        if zf == 0.0:
            lv.append(ring_at(lambda i: 0.0, lambda i: 0.02 * s if corner[i] else 0.0))
        else:
            zz = [zf * zr + rnd.uniform(-0.04, 0.04) * zr / 1.2 for _ in range(n)]
            dd = [max(0.005 * s, col[i] + ins * s + rnd.uniform(-0.025, 0.025) * s) * (1.8 if corner[i] else 1.0) for i in range(n)]
            lv.append(ring_at(lambda i, zz=zz: zz[i], lambda i, dd=dd: dd[i]))
            last_d = dd
    # rim never sticks out past the wall below it (no plate-like overhang); the snow lip is the rim -> inner slope
    rim_d = [last_d[i] + rnd.uniform(0.0, 0.012) * s for i in range(n)]
    rim_z = [zr + rnd.uniform(-0.35, 0.25) * cap for _ in range(n)]
    lv.append(ring_at(lambda i: rim_z[i], lambda i: rim_d[i]))
    # inner top ring: the rim pulled toward the centre (never offset along the normal, which folds at tight corners)
    inner = []
    for p in lv[-1]:
        r = math.hypot(p.x, p.y)
        k = min(0.35, 0.06 * s * rnd.uniform(0.8, 1.2) / max(r, 1e-6))
        inner.append(Vector((p.x * (1 - k), p.y * (1 - k), top - rnd.uniform(0.004, 0.012) * s)))
    lv.append(inner)
    m = Matrix.Rotation(math.radians(rot), 3, "Z")
    off = Vector((at[0], at[1], 0))
    rings = [[bm.verts.new(m @ p + off) for p in r] for r in lv]
    centre = bm.verts.new(m @ Vector((0, 0, top)) + off)
    faces = []
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((a[i], a[j], b[j], b[i])))
    top_ring = rings[-1]
    for i in range(n):
        faces.append(bm.faces.new((top_ring[i], top_ring[(i + 1) % n], centre)))
    faces.append(bm.faces.new(list(reversed(rings[0]))))
    return faces


# ---------------------------------------------------------------- tubes (bare tree)
def _frame(d):
    d = d.normalized()
    a = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    u = d.cross(a).normalized()
    return u, d.cross(u).normalized()


def tube(bm, pts, radii, sides, rnd, cap=True):
    """Tapered faceted tube along pts; radius 0 at the end makes a pointed tip."""
    off = rnd.uniform(0, TAU)
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            d = pts[1] - pts[0]
        elif i == len(pts) - 1:
            d = pts[-1] - pts[-2]
        else:
            d = (pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()
        if radii[i] <= 0:
            rings.append([bm.verts.new(p)])
            continue
        u, v = _frame(d)
        rings.append([bm.verts.new(p + (u * math.cos(off + k * TAU / sides) + v * math.sin(off + k * TAU / sides)) * radii[i])
                      for k in range(sides)])
    faces = []
    for a, b in zip(rings, rings[1:]):
        if len(b) == 1:
            faces += [bm.faces.new((a[k], a[(k + 1) % sides], b[0])) for k in range(sides)]
        else:
            faces += [bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k])) for k in range(sides)]
    if cap:
        faces.append(bm.faces.new(list(reversed(rings[0]))))
    return faces


def bare_tree(bm, at, H, seed):
    """Winter bare tree (vegetation sheet, winter TREES): short trunk with root flare, 3-4 limbs forking into twigs,
    tips pointed. Snow rule puts snow along the upper side of the limbs."""
    rnd = random.Random(seed)
    base = Vector((at[0], at[1], 0.0))
    r0 = 0.068 * H
    lean = Vector((rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), 0)) * H
    trunk = [base, base + Vector((0, 0, 0.12 * H)) + lean * 0.2, base + Vector((0, 0, 0.30 * H)) + lean * 0.6,
             base + Vector((0, 0, 0.44 * H)) + lean]
    faces = tube(bm, trunk, [r0 * 1.55, r0, r0 * 0.82, r0 * 0.70], 6, rnd)
    # root lobes
    for k in range(3):
        a = rnd.uniform(0, TAU) if k == 0 else a + TAU / 3 + rnd.uniform(-0.4, 0.4)
        dirv = Vector((math.cos(a), math.sin(a), 0))
        faces += tube(bm, [base + Vector((0, 0, 0.10 * H)), base + dirv * r0 * 2.6 + Vector((0, 0, 0.004 * H))],
                      [r0 * 0.55, 0.0], 4, rnd)
    fork = trunk[-1]
    limbs = 4
    a0 = rnd.uniform(0, TAU)
    for i in range(limbs):
        a = a0 + i * TAU / limbs + rnd.uniform(-0.35, 0.35)
        el = math.radians(rnd.uniform(26, 48))
        L = H * rnd.uniform(0.34, 0.44)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        mid = fork + d * L * 0.55
        bend = Vector((math.cos(a) * math.cos(el + 0.25), math.sin(a) * math.cos(el + 0.25), math.sin(el + 0.25)))
        end = mid + bend * L * 0.45
        start = fork - d * r0 * 0.6
        faces += tube(bm, [start, mid, end], [r0 * 0.66, r0 * 0.42, r0 * 0.22], 5, rnd, cap=False)
        faces += tube(bm, [end - bend * r0 * 0.2, end + bend * H * 0.10], [r0 * 0.22, 0.0], 4, rnd, cap=False)   # limb tip
        # twigs from the limb end and middle
        for (p, rr, ln) in [(end, r0 * 0.22, 0.20), (mid, r0 * 0.32, 0.17)]:
            for s in (-1, 1):
                ta = a + s * rnd.uniform(0.35, 0.75)
                te = math.radians(rnd.uniform(35, 70))
                td = Vector((math.cos(ta) * math.cos(te), math.sin(ta) * math.cos(te), math.sin(te)))
                tl = H * ln * rnd.uniform(0.75, 1.15)
                faces += tube(bm, [p - td * rr, p + td * tl * 0.6, p + td * tl], [rr * 0.9, rr * 0.5, 0.0], 4, rnd, cap=False)
    # one low side branch
    a = rnd.uniform(0, TAU)
    p = base + Vector((0, 0, 0.30 * H)) + lean * 0.6
    td = Vector((math.cos(a) * 0.75, math.sin(a) * 0.75, 0.66)).normalized()
    faces += tube(bm, [p - td * r0 * 0.5, p + td * 0.16 * H, p + td * 0.26 * H], [r0 * 0.40, r0 * 0.22, 0.0], 4, rnd, cap=False)
    for f in faces:
        f.material_index = 0
        for v in f.verts:              # the leaning trunk's base ring tilts a few cm under the ground: flatten it onto z = 0
            v.co.z = max(v.co.z, 0.0)
    return faces


# ---------------------------------------------------------------- crystals
def crystal(bm, base, d, r, L, sides, rnd, mi=2):
    """Pointed prism from base along d: body to 0.72 L, tip at L. Base ring kept above z = 0."""
    d = d.normalized()
    u, v = _frame(d)
    off = rnd.uniform(0, TAU)
    ring = lambda c, rr: [c + (u * math.cos(off + k * TAU / sides) + v * math.sin(off + k * TAU / sides)) * rr for k in range(sides)]
    b = ring(base, r * 0.92)
    for p in b:
        p.z = max(p.z, 0.0)
    t = ring(base + d * L * 0.72, r)
    vb = [bm.verts.new(p) for p in b]
    vt = [bm.verts.new(p) for p in t]
    tip = bm.verts.new(base + d * L)
    faces = [bm.faces.new((vb[k], vb[(k + 1) % sides], vt[(k + 1) % sides], vt[k])) for k in range(sides)]
    faces += [bm.faces.new((vt[k], vt[(k + 1) % sides], tip)) for k in range(sides)]
    faces.append(bm.faces.new(list(reversed(vb))))
    for f in faces:
        f.material_index = mi
    return faces


def crystal_cluster(bm, at, H, seed):
    """C03-C05: one tall crystal plus 3-5 leaning ones, a few snowy stones at the foot.
    Returns (stone_faces, crystal_faces)."""
    rnd = random.Random(seed)
    c = Vector((at[0], at[1], 0.0))
    cf = []
    main_d = Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12), 1.0))
    cf += crystal(bm, c + Vector((0, 0, 0.02)), main_d, 0.15 * H, H, 6, rnd)
    a0 = rnd.uniform(0, TAU)
    k = rnd.randint(3, 5)
    for i in range(k):
        a = a0 + i * TAU / k + rnd.uniform(-0.4, 0.4)
        tilt = rnd.uniform(0.30, 0.75)
        d = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)))
        p = c + Vector((math.cos(a), math.sin(a), 0)) * 0.10 * H + Vector((0, 0, 0.03))
        L = H * rnd.uniform(0.40, 0.72)
        cf += crystal(bm, p, d, L * rnd.uniform(0.17, 0.22), L, rnd.choice([5, 6]), rnd)
    sf = []
    for i in range(rnd.randint(2, 3)):
        a = rnd.uniform(0, TAU)
        s = H * rnd.uniform(0.16, 0.28)
        p = (at[0] + math.cos(a) * 0.20 * H, at[1] + math.sin(a) * 0.20 * H)
        sf += stone(bm, p, s * 0.9, s * 0.75, s, R_PEBBLE, seed * 11 + i, rnd.uniform(0, 360))
    return sf, cf


# ---------------------------------------------------------------- frosted bush
def frost_bush(bm, at, H, seed):
    """Winter BUSHES (frosted): 3-4 rounded faceted lobes plus ice blades poking out."""
    rnd = random.Random(seed)
    faces = []
    for i in range(rnd.randint(3, 4)):
        a = rnd.uniform(0, TAU)
        d = 0.0 if i == 0 else H * rnd.uniform(0.35, 0.55)
        h = H * (0.82 if i == 0 else rnd.uniform(0.50, 0.70))
        p = (at[0] + math.cos(a) * d, at[1] + math.sin(a) * d)
        faces += stone(bm, p, h * 0.70, h * 0.62, h, R_BLOB, seed * 13 + i, rnd.uniform(0, 360))
    for i in range(rnd.randint(6, 9)):
        a = rnd.uniform(0, TAU)
        tilt = rnd.uniform(0.25, 0.70)
        d = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)))
        base = Vector((at[0], at[1], 0)) + Vector((math.cos(a), math.sin(a), 0)) * H * rnd.uniform(0.15, 0.45) + Vector((0, 0, 0.25 * H))
        L = H * rnd.uniform(0.60, 0.95)
        faces += tube(bm, [base, base + d * L], [0.045 * H, 0.0], 3, rnd)
    for f in faces:
        f.material_index = 0
    return faces


# ---------------------------------------------------------------- rune stone
def rune_stone(bm, at, h, seed, rot=0.0):
    """RS03 snow rune: tall stone whose front (+X before rotation) is clamped flat, with a six-armed snowflake glyph
    0.012 m in front of it (MAT_Rune_Emissive, slot 2). Returns (stone_faces, glyph_faces)."""
    rnd = random.Random(seed)
    rx, ry = 0.36 * h, 0.32 * h
    xf = 0.68 * rx
    pts = ring_points(rnd, rx, ry, h, R_RUNE, peak=(-0.06 * rx, 0.0))
    for p in pts:
        p.x = min(p.x, xf)
    m = Matrix.Rotation(math.radians(rot), 3, "Z")
    off = Vector((at[0], at[1], 0))
    sf = hull(bm, [m @ p + off for p in pts])
    # glyph in the local YZ plane at x = xf + 0.012
    gx, cz, R = xf + 0.012, 0.44 * h, 0.17 * h
    quads = []
    def bar(c, ang, length, w):
        dv = Vector((math.cos(ang), math.sin(ang)))
        nv = Vector((-dv.y, dv.x)) * w / 2
        e = c + dv * length
        quads.append([c - nv, c + nv, e + nv, e - nv])
    centre = Vector((0.0, cz))
    for k in range(6):
        ang = math.pi / 2 + k * TAU / 6
        dv = Vector((math.cos(ang), math.sin(ang)))
        bar(centre + dv * R * 0.12, ang, R * 0.88, 0.022 * h)
        for frac, blen in ((0.48, 0.30), (0.74, 0.22)):
            c = centre + dv * R * frac
            for s in (-1, 1):
                bar(c, ang + s * math.radians(50), R * blen, 0.016 * h)
    hexa = [centre + Vector((math.cos(k * TAU / 6), math.sin(k * TAU / 6))) * R * 0.16 for k in range(6)]
    quads.append(hexa)
    gf = []
    for q in quads:
        vs = [bm.verts.new(m @ Vector((gx, p.x, p.y)) + off) for p in q]
        f = bm.faces.new(vs)
        f.material_index = 2
        gf.append(f)
    return sf, gf


def face_outward(faces, direction):
    """Flip open faces so their normal points along direction."""
    for f in faces:
        f.normal_update()
        if f.normal.dot(direction) < 0:
            f.normal_flip()
