---
name: lowpoly-env-assets
description: Generate and verify stylized low-poly environment assets (trees, rocks, cliffs, ground, border sets) in headless Blender and export Unity-ready FBX with hard size, pivot and budget gates.
---

# Low-poly environment assets → verified Unity FBX

Build stylized, faceted, flat-shaded environment assets from reference images with headless Blender (`blender --background --python ...`), export one FBX per asset for Unity (URP), and prove each file is right before reporting done.

This skill is a lightweight layer on top of `blender-image-to-3d`. Use that skill's scripts (`init_master.py`, `review_render.py`, `compose_review.py`, `validate.py`, `export_delivery.py --format FBX`, `roundtrip.py`) but skip its heavy phases: **no HIGH→LOW baking, no rig, no animation, no LODs** unless the user asks. If `blender-image-to-3d` is not installed, write equivalent bpy directly; the gates below still apply.

## Lessons this skill encodes (why the rules exist)

- **Scale comes from the Unity scene, never from guesses.** A first batch was sized from a character in the concept art and came out 3.5–11× too small. The scene was not built at the concept's scale. Size targets must be measured in the scene and written into `asset-standards.md` before modeling.
- **Different error factors per asset = build-script bug; one shared factor = export/import setting.** Diagnose before rescaling. Never fix scale by scaling the export.
- **Single rocks don't make a border.** Edges and biome borders are composed as a whole scene first, rendered from the game camera, then split into export chunks.
- **Mixed biome languages don't blend.** A grass-topped cliff next to snow-capped rocks reads as two worlds. One edge = one biome language.

## Step 0 — Load the project standards (mandatory)

Read `asset-standards.md` in the project root. For props (`PR_` assets) also read `asset-standards-props.md`; it wins where the two conflict, and its machine-readable targets (`PROP_UNIT`, `PROPS`) live in `tools/props_common.py`, which `tools/lowpoly_gate.py` imports for `PR_` names. If `asset-standards.md` is missing, create it from the template below, fill in only what the user has stated, and STOP to ask for the missing scene measurements. Tell the user how to measure in Unity:

- Drop a default Cube (scale 1,1,1) as a 1-unit ruler next to existing objects.
- For an imported FBX, expand it and add a Box Collider to the **child that has the Mesh Renderer**; its Size is the real size. A collider on a root without a renderer stays at the default 1,1,1 and measures nothing.
- Check the Transform Scale of reference objects. Existing scene props may be scaled (e.g. 0.006); measure world size, not local.

Template:

```markdown
# Asset standards — <project>
## Units & axes
1 Unity unit = 1 m. Unity Y-up. Blender Z-up, -Z forward on export, scale 1, transforms applied.
## Scene scale (measured in Unity)
- Play ground: <W> × <D>, grid <cols>×<rows>, cell <size>
- Reference tree: <W> × <H> × <D>
- Other references: ...
## Size classes (W × H × D, visible height above ground)
- Tree: ...   - Rock (single): ...   - Cliff chunk: ...   - Border module: length = N × cell
## Budgets (tris)
Tree ≤1500 · Rock ≤600 · Cliff ≤800 · Border piece ≤2500 · Debris ≤300 · Ground ≤200
## Look
Faceted, flat shading, no bevels, slight asymmetry. Facet size ≈ <x> m at tree scale; scale facets with object size.
Palette (hex): ...
## Materials (names only; Unity assigns URP shaders)
MAT_Stone, MAT_Snow, MAT_Bark, MAT_Leaf_<Color>, MAT_Grass, MAT_<Name>_Emissive (anything that glows gets its own).
## Pivots
Props: bottom-center on ground line. Border/modular pieces: bottom-start corner. Ground: center, y=0.
## Naming & output
EN_<Type>_<Biome>[_Variant] · FBX to output/FBX/ · sources in <asset>/ (master .blend, build/, review/)
## Biome layout
<which edge is which biome; the game camera position/rotation/FOV>
```

## Step 1 — Brief (one short block per asset)

For each asset, write: name, size class and exact target W×H×D from the standards, tri budget, pivot rule, materials, and the reference crop. Crop the specific panel(s) from the reference sheets into `ref/crops/` and compare against those, not the whole sheet. Use absolute paths for every render and output (relative paths have written renders outside the project before).

## Step 2 — Build

- All geometry in a re-runnable build script (`<asset>/build/*.py`); every dimension is a named constant in meters taken from the brief.
- Low-poly methods: rocks from icosphere/box + displacement + decimate/planar dissolve; trees from tapered trunk + 3–6 faceted canopy clumps (similar facet size to rocks, never one smooth blob, never tiny shards); cliffs from lofted/extruded profiles; ground as an exactly flat subdivided plane with UVs 0–1 across.
- Default to flat faces for environment assets and hard-surface props. Organic ingredients and fluids may use smooth or hybrid shading while retaining efficient low-poly geometry. Bottoms of rocks/cliffs may be buried below the ground line (0.1–0.3 × height) so they sit into the terrain.
- **Snow / top cover by face normal**, not separate geometry: after the final shape, assign `MAT_Snow` (or `MAT_Grass`) to faces whose world normal z > 0.6 and the base material to the rest. It stays correct in Unity as long as objects are only rotated around Y.

```python
import bpy
def assign_top_cover(obj, top_mat, base_mat, threshold=0.6):
    for m in (top_mat, base_mat):
        if m.name not in obj.data.materials: obj.data.materials.append(m)
    ti = obj.data.materials.find(top_mat.name); bi = obj.data.materials.find(base_mat.name)
    n_world = obj.matrix_world.to_3x3().inverted().transposed()
    for f in obj.data.polygons:
        f.material_index = ti if (n_world @ f.normal).normalized().z > threshold else bi
        f.use_smooth = False
```

## Step 3 — Composition-first for borders and biome edges

When the request is an edge, border or "make this side look like X":

1. Get the edge length and the game camera (position, rotation, FOV) from the standards or the user.
2. Compose the whole edge in one Blender scene in three depth layers: back (tall continuous silhouette), middle (main masses, interpenetrating), front (small rocks, debris, props, a ground-transition patch that overlaps the play ground).
3. Big/medium/small rhythm, no even spacing, no see-through gaps from the game camera; debris piles over every seam.
4. Render from the game camera and STOP for review.
5. After approval, split into 3–4 chunks along the edge (pivot bottom-start corner) plus reusable small pieces as separate FBX. Modular straight/corner pieces must share end cross-sections on the grid.

## Step 4 — Gates (an asset is done only when all pass)

1. **Look gate (guidance):** clay/silhouette render vs the crop with `review_render.py` + `compose_review.py`. For stylized assets treat IoU as guidance; read the images. Facet size must match previously approved assets.
2. **Export:** one FBX per asset to `output/FBX/`, Unity axes, scale 1, transforms applied, authored normals preserved.
3. **Hard gate:** run `tools/lowpoly_gate.py` on every exported FBX. Exit code 1 = FAIL: fix the build-script constants, rebuild, re-export, re-run. Never report a FAIL asset as done.
   `blender` below means the resolved binary (`$BLENDER_BIN` first; on Windows usually `C:\Program Files\Blender Foundation\Blender <ver>\blender.exe`). Use `python`, not `python3`, for helper scripts on Windows if `python3` is the Store stub.
4. **Report:** a table per batch: asset, target W×H×D, measured W×H×D, Δ%, tris/budget, pivot, materials, PASS/FAIL, plus one game-camera render.

```bash
blender --background --python tools/lowpoly_gate.py -- --fbx output/FBX/EN_Tree_Autumn.fbx --size 4.66 8.73 5.31 --tris 1500 --pivot bottom-center
blender --background --python tools/lowpoly_gate.py -- --fbx output/FBX/EN_Ground_Center.fbx --size 40.08 0 45.50 --tris 200 --pivot bottom-center --flat
```

The gate lives in `tools/lowpoly_gate.py`; do not write a copy. For `PR_` assets it takes targets from `tools/props_common.py` when `--size`/`--tris`/`--pivot` are omitted.

## Step 5 — Hand off for the Unity check

Tell the user what to verify after dragging the FBX in (Transform scale 1,1,1):
- Size vs a default Cube, or a Box Collider on the mesh child.
- Rotation 0,0,0 and upright; pivot on the ground line.
- Import authored normals for organic props. For unintended smoothing on faceted assets: Model import → Normals: Calculate, Smoothing Angle 0.
- Materials extracted with the expected MAT_ names; swap emissive ones to an emissive URP material.

Stop after each new asset type (first rock, first tree, first border) for user approval, then batch the rest with the approved settings locked. Never modify the Unity project unless asked.
