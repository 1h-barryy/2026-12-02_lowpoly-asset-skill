"""Unity FBX export through the skill's export_delivery.py, with the axis conversion baked into the
mesh (bake_space_transform=True) so objects import into Unity with identity rotation and scale 1.
Writes the manifest to --out and copies the FBX to --fbx-dir.

blender -b --python tools/export_fbx_unity.py -- --blend X.blend --out <asset>/exports --name EN_X \
    --fbx-dir output/FBX --inferred "..."
"""
import sys, os, shutil, importlib.util, argparse
import bpy

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     ".claude", "skills", "blender-image-to-3d", "scripts", "export_delivery.py")
spec = importlib.util.spec_from_file_location("export_delivery", SKILL)
ED = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ED)

_orig_fbx = bpy.ops.export_scene.fbx


class _FbxShim:
    """Forward to the real operator with Unity-friendly overrides."""
    def __call__(self, **kw):
        kw.update(bake_space_transform=True, axis_forward="-Z", axis_up="Y",
                  apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", global_scale=1.0,
                  use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
                  bake_anim=False, path_mode="AUTO", embed_textures=False)
        return _orig_fbx(**kw)

    def get_rna_type(self):
        return _orig_fbx.get_rna_type()


argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--fbx-dir", required=True)
own, rest = p.parse_known_args(argv)
a = ED.parse(rest + ["--format", "FBX", "--engine", "unity", "--no-animation"])

shim = _FbxShim()
# bpy.ops submodules are read-only, so replace the module's export() instead of the operator.


def export(path, objs, args):
    ED.select_only(objs)
    shim(filepath=path, use_selection=True, object_types={"MESH", "EMPTY", "ARMATURE"}, add_leaf_bones=False,
         use_armature_deform_only=True, use_custom_props=True)
    print("exported", path, "objects", len(objs))


ED.export = export
ED.main(a)
os.makedirs(own.fbx_dir, exist_ok=True)
src = os.path.join(a.out, a.name + ".fbx")
dst = os.path.join(own.fbx_dir, a.name + ".fbx")
shutil.copy2(src, dst)
print("FBX delivered", dst)
