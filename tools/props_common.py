"""Single machine source for PR_ prop targets (asset-standards-props.md §1, §5, §6).

CELL_W/CELL_D, PROP_UNIT and PROPS are the only place prop sizes, budgets, pivots and slot limits are written.
asset-standards-props.md §6 is GENERATED from PROPS — edit here, then regenerate:
    python tools/props_common.py            # rewrites the §6 table between the PROPS_TABLE markers
Prop build scripts:   sys.path.insert(0, <project>/tools); from props_common import CELL_W, CELL_D, PROPS
tools/lowpoly_gate.py imports PROPS/lookup() for PR_ names.
No bpy import here (plain Python), so it is safe to import anywhere.

Sizing (2026-11-12, game context: Overcooked-like co-op cooking; props are gameplay stations and held items):
  stations     sized by FOOTPRINT as a fraction of one grid cell (CELL_W x CELL_D); height follows the silhouette
  held items   sized relative to the character — character height not given yet, so their rows are TBD
  decor        still PROP_UNIT ratios (legacy anchor, decor only) until decor is re-anchored to the stations

PROPS entry fields (None = TBD -> the gate WARNs and skips that check):
  desc       short description shown in the table (or None)
  size       ("footprint", (fw, fd))  W = fw x CELL_W, D = fd x CELL_D; H not checked (follows the silhouette);
                                      fd None = only the long side (W) is set, D follows the shape (not checked)
             ("length_cell", x)       longest dimension = x x CELL_W x HELD_SCALE (provisional, character TBD)
             ("height_cell", x | (lo, hi))  full height = x x CELL_W x HELD_SCALE (or a range, e.g. mug + garnish)
             ("max_m", m)             largest dimension in metres (full extent), +-3 %
  height     optional: exact station height in m (e.g. TABLE_H), checked +-3 %; height_text = its §6 label
  flat_top   optional True: the top surface must be flat and level (gate: all top verts within 0.005 m)
             ("dims", (W, H, D))      PROP_UNIT ratio per axis, Unity W x H x D
             ("length", x | (lo, hi)) longest dimension, PROP_UNIT ratio or ratio range
             ("height", (lo, hi))     visible height H, PROP_UNIT ratio range
             ("max", (lo, hi))        largest dimension, PROP_UNIT ratio range (§6 names no axis)
             None                     not checkable yet; size_text is printed instead
  size_text  table text when size is None
  tris       max triangles (§6 budgets, 2026-11-12: low poly is a priority, fewer tris wins)
  pivot      "bottom-center" | "start-point" | "grip" (held item: origin on the handle axis, long axis +Y Unity)
             | "base-center" (origin on y = 0 at the main body's centre; handle / garnish not centred)
             | "hinge" (door: origin on its left vertical edge at the bottom, opens by rotating around +Y) | None (TBD)
  slots      max material count (§5: 4 per base prop, 8 per Dressed version, 2 per decor piece)
"""
import os, re, fnmatch

CELL_W = 6.68     # m, grid cell along Unity X (asset-standards.md, measured in the Unity scene)
CELL_D = 6.50     # m, grid cell along Unity Z
PROP_UNIT = 1.6   # m. LEGACY: no longer the anchor for stations or held items (2026-11-12). Still used by the
                  # decor rows below and as the gate's ground-contact tolerance (0.01 x PROP_UNIT). [TBD]

HELD_SCALE = 1.0  # one knob for every held / carried item: length = ratio x CELL_W x HELD_SCALE ("length_cell" rows).
                  # Retune the whole set here once the character height is known, then rebuild.
KIT_MAX_MATERIALS = 8   # §7.1: one shared material set per kit FBX
TABLE_H = 0.2 * CELL_W  # m, height of table-like stations (top surface). [TBD] provisional until the character height

# PR_Cabinet_Storage (2026-11-19): assembled station, one FBX with several objects (body, hinged door, crystals,
# shelf contents). Shared here because the door / content rows are derived from the body's opening.
CAB_W, CAB_D = 0.40 * CELL_W, 0.35 * CELL_D   # footprint 40 % x 35 % of a cell (incl. the front frame)
CAB_H = 1.0 * CAB_W                            # body height incl. the top rim (v2 2026-11-19: ~1.0 x W; v1 1.25 x W)
CAB_RIM_H = 0.26                               # wood rim on the top edge
CAB_SIDE, CAB_SILL = 0.40, 0.22                # carcass margin beside / above-below the front opening (v1 sill 0.30;
                                               # 0.22 keeps every shelf level tall enough for its content row)
CAB_GAP = 0.03                                 # door gap to the opening on every side
CAB_DOOR_H = CAB_H - CAB_RIM_H - 2 * CAB_SILL - 2 * CAB_GAP   # door = opening height - 2 gaps


def held_length(name):
    """Target length (m) of a "length_cell" row: ratio x CELL_W x HELD_SCALE."""
    kind, v = PROPS[name]["size"]
    assert kind == "length_cell", name
    return v * CELL_W * HELD_SCALE


def held_height(ratio):
    """Height (m) of a held / carried item from its "height_cell" ratio: ratio x CELL_W x HELD_SCALE."""
    return ratio * CELL_W * HELD_SCALE


PROPS = {
    # ---- stations (footprint as a fraction of one cell; height follows the silhouette) ----
    "PR_Bin_*":                 dict(desc="trash bin station; exploration: Stump / Trunk / Bucket", size=None,
                                     size_text="footprint **[TBD]** (exploring 0.40 / 0.60 × CELL_W)",
                                     tris=250, pivot="bottom-center", slots=4),
    "PR_Bin_*_Dressed_*":       dict(desc="bin station + decor", size=None, size_text="footprint **[TBD]** incl. decor",
                                     tris=500, pivot="bottom-center", slots=8),
    "PR_Canister_Wood":         dict(desc="lid, handle, rune", size=None, size_text="footprint **[TBD]**",
                                     tris=300, pivot="bottom-center", slots=4),
    "PR_Pot_Stone":             dict(desc="body, lid, amber knob, two handles, rune; long side incl. handles",
                                     size=("footprint", (0.45, None)), tris=350, pivot="bottom-center", slots=4),
    "PR_Board_Wood":            dict(desc="cutting board with hole handle; long side incl. handle",
                                     size=("footprint", (0.50, None)), tris=60, pivot="bottom-center", slots=4),
    "PR_Table_Stone":           dict(desc="near-square octagon slab on 2 boulder legs, leaf rune; top is a placement surface",
                                     size=("footprint", (4.5 / CELL_W, 4.4 / CELL_D)),   # user: ~4.5 x 4.4 m
                                     height=TABLE_H, flat_top=True,
                                     tris=200, pivot="bottom-center", slots=4),
    # PR_Cabinet_Storage.fbx: assembled station (gate: lowpoly_gate.py --kit --assembled)
    "PR_Cabinet_Body":          dict(desc="storage cabinet: cream box, wood frame on the front opening and the top edge, "
                                          "hollow with 2 shelves",
                                     size=("footprint", (0.40, 0.35)), height=CAB_H, height_text="1.0 × W",
                                     tris=250, pivot="bottom-center", slots=4),
    "PR_Cabinet_Door":          dict(desc="separate door: cream panel, wood frame, handle; opens around +Y",
                                     size=("max_m", CAB_DOOR_H), tris=60, pivot="hinge", slots=4),
    "PR_Jar_Purple":            dict(desc="cabinet content (shelf)", size=("max_m", 0.55), tris=40,
                                     pivot="bottom-center", slots=2),
    "PR_Jar_Honey":             dict(desc="cabinet content (shelf)", size=("max_m", 0.55), tris=40,
                                     pivot="bottom-center", slots=2),
    "PR_Crate_Berries":         dict(desc="cabinet content (shelf)", size=("max_m", 0.75), tris=40,
                                     pivot="bottom-center", slots=2),
    "PR_Sack_Grain":            dict(desc="cabinet content (shelf)", size=("max_m", 0.62), tris=40,
                                     pivot="bottom-center", slots=2),
    "PR_Pot_Lid":               dict(desc="separate lid + amber knob (kit); tris count inside the pot's budget",
                                     size=None, size_text="fits the PR_Pot_Stone rim", tris=None,
                                     tris_with="PR_Pot_Stone", pivot="bottom-center", slots=4),
    # ---- held / carried items: provisional length = ratio x CELL_W x HELD_SCALE (character height TBD) ----
    # utensil ratios keep the v0.1 relative lengths (spoon 1.0, knife / whisk 0.93, ladle 1.07) at spoon = 0.25
    "PR_Utensil_Knife_Chef":    dict(desc=None, size=("length_cell", 0.233), tris=50, pivot="grip", slots=4),
    "PR_Utensil_Knife_Cleaver": dict(desc="not in the ref sheet", size=("length_cell", 0.22), tris=50, pivot="grip", slots=4),
    "PR_Utensil_Knife_Paring":  dict(desc="not in the ref sheet", size=("length_cell", 0.15), tris=40, pivot="grip", slots=4),
    "PR_Utensil_Spoon":         dict(desc=None, size=("length_cell", 0.25), tris=50, pivot="grip", slots=4),
    "PR_Utensil_Spatula":       dict(desc=None, size=("length_cell", 0.25), tris=60, pivot="grip", slots=4),
    "PR_Utensil_Ladle":         dict(desc=None, size=("length_cell", 0.267), tris=60, pivot="grip", slots=4),
    "PR_Utensil_Tongs":         dict(desc=None, size=("length_cell", 0.25), tris=80, pivot="grip", slots=4),
    "PR_Utensil_Whisk":         dict(desc=None, size=("length_cell", 0.233), tris=120, pivot="grip", slots=4),
    "PR_Utensil_RollingPin":    dict(desc="not in the ref sheet", size=("length_cell", 0.25), tris=40, pivot="grip", slots=4),
    "PR_Bowl_Wood":             dict(desc="not in the ref sheet; length = diameter", size=("length_cell", 0.16),
                                     tris=60, pivot="bottom-center", slots=4),
    "PR_Plate_Wood":            dict(desc="not in the ref sheet; length = diameter", size=("length_cell", 0.18),
                                     tris=30, pivot="bottom-center", slots=4),
    "PR_Mug_Wood":              dict(desc="empty mug; the shared mesh of every PR_Drink_*", size=("height_cell", 0.12),
                                     tris=80, pivot="base-center", slots=4),
    "PR_Ingredient_Tomato":     dict(desc="plump tomato with leafy calyx", size=("length_cell", 0.10),
                                     tris=650, pivot="bottom-center", slots=3, shading="hybrid"),
    "PR_Drink_Bad_Sludge":      dict(desc="standalone failed drink spill", size=("length_cell", 0.16),
                                     tris=900, pivot="bottom-center", slots=3, shading="hybrid"),
    "PR_Drink_Bad_Overflow":    dict(desc="identical PR_Mug_Wood mesh + purple sludge heaped above the rim, green slime "
                                          "with drips, skull rune",
                                     size=("height_cell", (0.12, 0.20)), tris=160, pivot="base-center", slots=4),
    "PR_Drink_*":               dict(desc="identical PR_Mug_Wood mesh + liquid + garnish (garnish may rise above the rim)",
                                     size=("height_cell", (0.12, 0.20)), tris=120, pivot="base-center", slots=4),
    # ---- decor (PROP_UNIT ratios, legacy anchor) ----
    "PR_Decor_Vine_*":          dict(desc=None, size=("length", (0.4, 0.8)), tris=60, pivot="start-point", slots=2),
    "PR_Decor_Mushroom_*":      dict(desc="cluster of 1–2", size=("height", (0.15, 0.3)), tris=40,
                                     pivot="bottom-center", slots=2),
    "PR_Decor_MossSkirt_*":     dict(desc="moss ring around a base", size=None, size_text="matches base diameter",
                                     tris=80, pivot="bottom-center", slots=2),
    "PR_Decor_Flower_*":        dict(desc=None, size=("max", (0.06, 0.1)), tris=16, pivot="bottom-center", slots=2),
    "PR_Decor_Pebble_*":        dict(desc=None, size=("max", (0.1, 0.2)), tris=20, pivot="bottom-center", slots=2),
}


def footprint_m(fw, fd):
    """Footprint fractions of one cell -> (W, D) in metres; fd None -> D None (not set)."""
    return fw * CELL_W, (None if fd is None else fd * CELL_D)


def lookup(name):
    """Resolve an asset name to (key, entry): exact, then the most specific matching wildcard (e.g. _Dressed_*
    before PR_Bin_*), then strip one trailing _<Variant> and retry both. Returns (None, None) when nothing matches."""
    def match(n):
        if n in PROPS:
            return n
        hits = [k for k in PROPS if "*" in k and fnmatch.fnmatchcase(n, k)]
        return max(hits, key=lambda k: len(k.replace("*", ""))) if hits else None
    k = match(name)
    if k is None and "_" in name[3:]:
        k = match(name.rsplit("_", 1)[0])
    return (k, PROPS[k]) if k else (None, None)


# ---------- §6 table generation ----------

def _r(v):    # ratio text: 1.0 stays "1.0", 0.85 -> "0.85"
    return f"{v:.1f}" if float(v).is_integer() else f"{v:g}"


def _m(v):    # metres at PROP_UNIT
    return f"{round(v * PROP_UNIT, 3):g}"


def _span(v, fn):
    return f"{fn(v[0])}–{fn(v[1])}" if isinstance(v, tuple) else fn(v)


def size_text(e):
    s = e["size"]
    if s is None:
        return e.get("size_text", "**[TBD]**")
    kind, v = s
    if kind == "footprint":
        w, d = footprint_m(*v)
        if d is None:
            return f"footprint long side {_r(v[0])} × CELL_W ({w:.2f} m); depth follows the shape"
        return f"footprint {_r(v[0])} × {_r(v[1])} cell ({w:.2f} × {d:.2f} m)"
    if kind == "length_cell":
        return f"length {_r(v)} × CELL_W × HELD_SCALE ({v * CELL_W * HELD_SCALE:.2f} m), provisional"
    if kind == "height_cell":
        m = lambda x: f"{x * CELL_W * HELD_SCALE:.2f}"
        return f"height {_span(v, _r)} × CELL_W × HELD_SCALE ({_span(v, m)} m), provisional"
    if kind == "max_m":
        return f"largest dim {v:.2f} m"
    if kind == "dims":
        return f"{' × '.join(_r(x) for x in v)} × PROP_UNIT ({' × '.join(_m(x) for x in v)} m)"
    label = {"length": "length ", "height": "height ", "max": ""}[kind]
    return f"{label}{_span(v, _r)} × PROP_UNIT ({_span(v, _m)} m)"


def render_table():
    pivots = {"bottom-center": "Bottom center", "start-point": "Start point",
              "grip": "Grip point, long axis +Y", "base-center": "Body bottom center, long axis +Y",
              "hinge": "Hinge edge (left, bottom), opens around +Y", None: "**[TBD]**"}
    rows = ["| Asset | Size | Max tris | Pivot | Max materials |", "|---|---|---|---|---|"]
    for k, e in PROPS.items():
        name = f"`{k}`" + (f" ({e['desc']})" if e.get("desc") else "")
        slots = str(e["slots"]) if e["slots"] is not None else "**[TBD]**"
        tris = e["tris"] if e["tris"] is not None else f"in `{e.get('tris_with')}`"
        size = size_text(e)
        if e.get("height"):
            size += f"; height {e.get('height_text', 'TABLE_H')} = {e['height']:.3f} m **[TBD]**"
        if e.get("flat_top"):
            size += "; flat level top"
        rows.append(f"| {name} | {size} | {tris} | {pivots[e['pivot']]} | {slots} |")
    return "\n".join(rows)


BEGIN, END = "<!-- PROPS_TABLE:BEGIN (generated by tools/props_common.py — do not edit by hand) -->", "<!-- PROPS_TABLE:END -->"


def write_table(md_path=None):
    md_path = md_path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                      "asset-standards-props.md")
    text = open(md_path, encoding="utf-8").read()
    pat = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)
    if not pat.search(text):
        raise SystemExit(f"markers not found in {md_path}")
    block = f"{BEGIN}\n{render_table()}\n{END}"
    open(md_path, "w", encoding="utf-8", newline="\n").write(pat.sub(lambda _: block, text))
    print("PROPS_TABLE written", os.path.basename(md_path), f"CELL={CELL_W}x{CELL_D}", f"rows={len(PROPS)}")  # basename: console may be cp1252


if __name__ == "__main__":
    write_table()
