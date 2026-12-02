"""Run the skill's review_render.py with the Standard view transform in material mode instead of AgX
(blender-5-notes: Standard keeps saturated painted colours close to the sheet; AgX washes them out).
Review-only: does not touch any asset or material. Same arguments as review_render.py."""
import os, sys
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   ".claude", "skills", "blender-image-to-3d", "scripts", "review_render.py")
code = open(SRC, encoding="utf-8").read()
old = 'scene.view_settings.view_transform = "AgX" if a.mode == "material" else "Standard"'
assert old in code, "review_render.py changed; update the wrapper"
code = code.replace(old, 'scene.view_settings.view_transform = "Standard"')
g = {"__name__": "__main__", "__file__": SRC}
exec(compile(code, SRC, "exec"), g)
