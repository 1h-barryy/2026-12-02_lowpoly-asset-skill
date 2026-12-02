"""Closed ring-loft parts for organic props, sized from the shared prop targets."""
import argparse
import sys
from math import cos, sin, tau
from pathlib import Path

import bmesh
import bpy
from props_common import held_length


class Prop:
    def __init__(self):
        parser = argparse.ArgumentParser()
        parser.add_argument("--master", required=True)
        args, _ = parser.parse_known_args(sys.argv[sys.argv.index("--") + 1:])
        self.path = Path(args.master)
        self.name = self.path.parent.name
        bpy.ops.wm.open_mainfile(filepath=str(self.path))
        self.low = bpy.data.collections["LOW"]
        for obj in list(self.low.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.orphans_purge(do_recursive=True)
        self.parts = []

    def material(self, name, hex_color, roughness):
        srgb = bytes.fromhex(hex_color)
        rgb = [((c / 255 + .055) / 1.055) ** 2.4 for c in srgb]
        mat = bpy.data.materials.new("MAT_" + name)
        mat.diffuse_color = (*rgb, 1)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = mat.diffuse_color
        bsdf.inputs["Roughness"].default_value = roughness
        return mat

    def loft(self, name, rings, mat, smooth=True):
        """Wind equal-size rings from base to tip and fan their end caps."""
        n = len(rings[0])
        verts = [p for ring in rings for p in ring]
        faces = []
        for k in range(len(rings)-1):
            for j in range(n):
                a, b = k*n+j, k*n+(j+1)%n
                faces.append((a,b,b+n,a+n))
        for k in (0,len(rings)-1):
            center = tuple(sum(p[i] for p in rings[k])/n for i in range(3))
            pole = len(verts)
            verts.append(center)
            for j in range(n):
                faces.append((pole,k*n+j,k*n+(j+1)%n))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name,mesh)
        self.low.objects.link(obj)
        obj.data.materials.append(mat)
        for f in mesh.polygons:
            f.use_smooth = smooth
        self.parts.append(obj)

    def radial(self, name, n, levels, point, mat, smooth=True):
        self.loft(name, [[point(tau*j/n, r, z) for j in range(n)] for r,z in levels],mat,smooth)

    def finish(self):
        coords = [v.co for o in self.parts for v in o.data.vertices]
        lo = [min(v[i] for v in coords) for i in range(3)]
        hi = [max(v[i] for v in coords) for i in range(3)]
        origin = [(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]
        scale = held_length(self.name)/max(b-a for a,b in zip(lo,hi))
        bpy.ops.object.select_all(action="DESELECT")
        for o in self.parts:
            for v in o.data.vertices:
                v.co = [(v.co[i]-origin[i])*scale for i in range(3)]
            o.select_set(True)
        bpy.context.view_layer.objects.active = self.parts[0]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(island_margin=.018)
        bpy.ops.object.mode_set(mode="OBJECT")
        for o in self.parts:
            mod = o.modifiers.new("Delivery triangles","TRIANGULATE")
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(self.path))
        print("[built]",self.name,(hi[2]-lo[2])*scale)
