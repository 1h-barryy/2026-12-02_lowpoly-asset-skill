"""Machine-readable targets for EN_ objects inside kit FBX files (asset-standards.md "Rock kit"; kit rules from
asset-standards-props.md §7.1). Single-asset EN_ FBX keep their targets in tools/bbox_check.py TARGETS.
tools/lowpoly_gate.py --kit looks EN_ object names up here (exact name).

Row keys:
  size   ("max_m", metres): largest of W, D and full height (incl. the sunk part), ±tol
  hw     visible height (above y = 0) / W, checked ±HW_TOL (None = free)
  tris   max triangles per object
  pivot  "bottom-center": XY bbox centre at the origin, origin on y = 0
         ("wh_m", (W, H)): width = max(W, D) and visible height (above y = 0), metres, ±tol
  sink   the lowest point sits sink x largest dim below the pivot (so rocks don't float on uneven ground)
  sink_m the lowest point sits sink_m metres below the pivot (absolute; used instead of sink)
  slots  max materials per object
"""

HW_TOL = 0.05
ROCK_SINK = 0.02

_SMALL = dict(size=("max_m", 0.6), hw=None, tris=40, pivot="bottom-center", sink=ROCK_SINK, slots=2)
# v2 (2026-11-17): Medium / Large read too flat -> H/W 0.85 / 0.80 (v1: free / 0.65); small rocks unchanged
_MEDIUM = dict(size=("max_m", 1.5), hw=0.85, tris=80, pivot="bottom-center", sink=ROCK_SINK, slots=2)
_STUMP = dict(hw=None, tris=80, pivot="bottom-center", sink_m=0.02, slots=2)
_LARGE = dict(size=("max_m", 3.5), hw=0.80, tris=150, pivot="bottom-center", sink=ROCK_SINK, slots=2)

ENV = {
    # rock kit (2026-11-17): EN_Rock_Kit_Forest / EN_Rock_Kit_Winter share these meshes
    "EN_Rock_Small_A": dict(_SMALL, desc="small rounded rock"),
    "EN_Rock_Small_B": dict(_SMALL, desc="small flat rock with a ridge top"),
    "EN_Rock_Medium_A": dict(_MEDIUM, desc="medium dome boulder, top leaning to +X"),
    "EN_Rock_Medium_B": dict(_MEDIUM, desc="medium elongated loaf, flatter top"),
    "EN_Rock_Large_A": dict(_LARGE, desc="large egg-dome rock, top leaning to -X"),
    "EN_Rock_Large_B": dict(_LARGE, desc="large broad rock, low belly, flatter top"),
    # stump kit (2026-11-19): EN_Stump_Kit_Forest, solid stumps (EN_Tree_Autumn trunk / PR_Bin_Stump form language)
    "EN_Stump_Forest_A": dict(_STUMP, size=("wh_m", (1.4, 1.0)), desc="short wide stump, 3 roots"),
    "EN_Stump_Forest_B": dict(_STUMP, size=("wh_m", (1.2, 1.6)), desc="taller narrower stump, 3 roots"),
}


def lookup(name):
    """Exact name -> (key, row); Blender import suffixes (.001) and a biome suffix (_Forest / _Winter, the
    single-rock FBX split from the kits) are ignored. No match -> (None, None)."""
    base = name.split(".")[0]
    for sfx in ("_Forest", "_Winter"):
        if base.endswith(sfx) and base[:-len(sfx)] in ENV:
            base = base[:-len(sfx)]
    return (base, ENV[base]) if base in ENV else (None, None)
