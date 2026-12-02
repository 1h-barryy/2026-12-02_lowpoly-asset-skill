"""Crop reference panels from the concept sheets into ref/crops/.
Run with Blender's python + Pillow on PYTHONPATH:  python tools/crop_refs.py <group>
Boxes are pixel boxes (l, t, r, b) on the 1448x1086 sheets, read by eye from the sheet."""
import sys, os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "ref")
OUT = os.path.join(REF, "crops")
GROUND = os.path.join(REF, "Environmental", "refsheet_ground.png.png")       # sheets moved to ref/Environmental/
VEG = os.path.join(REF, "Environmental", "refsheet_vegetation.png.png")
TRASH = os.path.join(REF, "Asset", "magical forest trashcan.png")   # 1672x941 props sheet (2026-11-12)
KITCHEN = os.path.join(REF, "Asset", "magical forest util prop.png")  # 1536x1024 kitchenware sheet (2026-11-12)
STATION = os.path.join(REF, "Asset", "stone_station_drinks.png.png")  # 1214x1295 stone station + drinks sheet
DRINKS = os.path.join(REF, "Asset", "drinks_4types.png.png")          # 1312x1199 four drinks sheet
# 2026-11-19: these two arrived in ref/ itself with the folder name folded into the file name; used as-is (no rename)
CABINET = os.path.join(REF, "refAssetstorage_cabinet.png.png")        # 1457x625 storage cabinet sheet
OVERFLOW = os.path.join(REF, "refAssetdrink_bad_overflow.png")        # 1448x1086 overflowing bad drink sheet

CROPS = {
    "rock": [
        (GROUND, "R03_rock_L.png", (205, 128, 335, 213)),
        (GROUND, "SB02_boulder_M.png", (768, 136, 890, 216)),
        (GROUND, "P02_pile.png", (1198, 145, 1318, 206)),
        (GROUND, "PALETTE.png", (1158, 282, 1428, 324)),
        (GROUND, "STYLE_NOTES.png", (1150, 334, 1440, 434)),
    ],
    "batch": [
        (GROUND, "MC02_cliff_2x1.png", (105, 495, 235, 598)),
        (GROUND, "MC01_cliff_1x1.png", (25, 520, 100, 598)),
        (GROUND, "T01_ground_tile.png", (690, 900, 753, 965)),
        (GROUND, "GROUND_GRID.png", (300, 860, 690, 1060)),
        (GROUND, "CM01_center_core.png", (742, 685, 918, 762)),
        (VEG, "PALETTE_VEG.png", (945, 30, 1122, 72)),
        (VEG, "AUTUMN_hero_golden.png", (272, 120, 380, 222)),
        (VEG, "AUTUMN_hero_orange.png", (386, 120, 488, 222)),
        (VEG, "AUTUMN_turn_000.png", (587, 140, 636, 195)),
        (VEG, "AUTUMN_turn_090.png", (636, 138, 690, 196)),
        (VEG, "AUTUMN_turn_180.png", (688, 138, 744, 196)),
        (VEG, "AUTUMN_turn_270.png", (742, 138, 796, 196)),
        (VEG, "PINK_hero.png", (270, 372, 390, 474)),
        (VEG, "PINK_turn_000.png", (584, 390, 641, 448)),
        (VEG, "PINK_turn_090.png", (636, 392, 690, 448)),
        (VEG, "PINK_turn_180.png", (688, 392, 744, 448)),
        (VEG, "PINK_turn_270.png", (745, 390, 793, 448)),
    ],
    # tree variants (2026-11-09): the 2nd/3rd trees in each biome's TREES panel (front views only)
    "variants": [
        (VEG, "AUTUMN_hero_orange.png", (386, 120, 488, 222)),
        (VEG, "AUTUMN_hero_red.png", (488, 136, 575, 222)),
        (VEG, "PINK_hero_2.png", (395, 378, 495, 474)),
        (VEG, "PINK_hero_purple.png", (493, 380, 576, 474)),
    ],
    # PR_Bucket_Wood (2026-11-12): top row of the trashcan sheet — panel 1 (3/4, elevated), panel 3 (near-front,
    # low elevation), panel 4 (high top-down). Panels include decor; the clean bucket ignores it.
    "bucket": [
        (TRASH, "bucket_persp.png", (55, 80, 405, 485)),
        (TRASH, "bucket_front.png", (920, 90, 1230, 475)),
        (TRASH, "bucket_top.png", (1280, 95, 1630, 470)),
    ],
    # kitchenware (2026-11-12): sheet columns are persp / front / side / persp (back, not cropped) / top.
    # Rows: board y 20-160, pot y 280-440, spoon y 455-555. Panels include decor (vines, moss, flowers).
    "kitchenware": [
        (KITCHEN, "pot_persp.png", (418, 288, 627, 440)),
        (KITCHEN, "pot_front.png", (668, 288, 870, 440)),
        (KITCHEN, "pot_side.png", (896, 288, 1030, 440)),
        (KITCHEN, "pot_top.png", (1296, 290, 1492, 440)),
        (KITCHEN, "board_persp.png", (408, 33, 620, 164)),
        (KITCHEN, "board_front.png", (678, 18, 862, 160)),
        (KITCHEN, "board_side.png", (933, 18, 977, 160)),
        (KITCHEN, "board_top.png", (1278, 26, 1507, 160)),
        (KITCHEN, "spoon_persp.png", (431, 460, 620, 554)),
        (KITCHEN, "spoon_front.png", (666, 468, 870, 547)),
        (KITCHEN, "spoon_side.png", (920, 493, 1017, 537)),
        (KITCHEN, "spoon_top.png", (1296, 473, 1500, 547)),
    ],
    # PR_Table_Stone (2026-11-12): hero (persp), "Three Views" front / side, top view; back view not cropped
    "stone_table": [
        (STATION, "table_persp.png", (35, 90, 490, 400)),
        (STATION, "table_front.png", (518, 92, 664, 192)),
        (STATION, "table_side.png", (680, 92, 782, 192)),
        (STATION, "table_top.png", (628, 260, 788, 352)),
    ],
    # PR_Drinks_Kit (2026-11-12): drinks_4types sheet, one row per drink; columns persp / front / side / top
    "drinks": [
        (DRINKS, f"drink_{n}_{v}.png", (x0, y0 + dy, x1, y1 + dy))
        for n, dy in (("tea", 0), ("berry", 297), ("honey", 590), ("bad", 885))
        for v, x0, y0, x1, y1 in (("persp", 32, 55, 292, 290), ("front", 312, 95, 472, 265),
                                  ("side", 482, 95, 622, 265), ("top", 782, 100, 918, 240))
    ],
    # PR_Cabinet_Storage (2026-11-19): 3/4 closed, front / side / back, top-down (gameplay), open 3/4, open top-down,
    # palette column (swatches 1-6 top to bottom)
    "cabinet": [
        (CABINET, "cabinet_persp.png", (55, 80, 360, 510)),
        (CABINET, "cabinet_front.png", (405, 55, 555, 270)),
        (CABINET, "cabinet_side.png", (585, 55, 705, 270)),
        (CABINET, "cabinet_back.png", (735, 55, 880, 270)),
        (CABINET, "cabinet_top.png", (945, 75, 1180, 265)),
        (CABINET, "cabinet_open_persp.png", (460, 300, 760, 575)),
        (CABINET, "cabinet_open_top.png", (840, 335, 1150, 575)),
        (CABINET, "cabinet_palette.png", (1225, 78, 1263, 302)),
    ],
    # PR_Drink_Bad_Overflow (2026-11-19): hero (persp), front (skull), side (handle toward camera), back, top;
    # cutaway / close-up / scene panels not cropped
    "drink_bad_overflow": [
        (OVERFLOW, "overflow_persp.png", (60, 25, 560, 590)),
        (OVERFLOW, "overflow_front.png", (625, 30, 940, 310)),
        (OVERFLOW, "overflow_side.png", (1040, 30, 1290, 310)),
        (OVERFLOW, "overflow_back.png", (640, 320, 940, 590)),
        (OVERFLOW, "overflow_top.png", (1040, 330, 1350, 590)),
    ],
    # remaining utensils for PR_Kitchen_Kit (2026-11-12): persp / front / top columns of the same sheet
    "kitchenware_utensils": [
        (KITCHEN, n + "_" + v + ".png", (x0, y0, x1, y1))
        for n, y0, y1 in (("knife", 185, 275), ("spatula", 570, 652), ("ladle", 660, 768),
                          ("tongs", 795, 872), ("whisk", 900, 982))
        for v, x0, x1 in (("persp", 412, 628), ("front", 662, 872), ("top", 1288, 1502))
    ],
}


def main(group):
    os.makedirs(OUT, exist_ok=True)
    for src, name, box in CROPS[group]:
        im = Image.open(src).convert("RGB").crop(box)
        im.save(os.path.join(OUT, name))
        print(name, im.size)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "rock")
