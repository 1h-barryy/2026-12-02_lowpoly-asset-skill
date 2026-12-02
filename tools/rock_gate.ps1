# Silhouette gate for EN_Rock_Winter: per-panel renders vs cleaned reference mattes.
# usage: pwsh tools/rock_gate.ps1 <stage: blockout|low> <prefix: BLK_|EN_Rock_Winter>
param([string]$Stage = "blockout")
$ErrorActionPreference = "Stop"
$B  = "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
$PY = "C:\Program Files (x86)\Steam\steamapps\common\Blender\5.2\python\bin\python.exe"
$env:PYTHONPATH = "C:\Users\barryy\AppData\Local\Temp\claude\af5bd797c9f8aee7\585d8c1c-a033-4685-8cf8-2d20ff84d82e\scratchpad\pylib"
$S  = "C:\1h-barry\机器坏人的program\SandBox\.claude\skills\blender-image-to-3d\scripts"
$A  = "C:\1h-barry\机器坏人的program\SandBox\EN_Rock_Winter"
$M  = "$A\EN_Rock_Winter_master.blend"
& $B -b --factory-startup --python "$A\build\rock_build.py" -- --master $M --stage $Stage 2>&1 | Select-String "^\[0|Error|Traceback"
$groups = @{ r03 = @("BLK_Main", "R03_rock_L_matte"); sb02 = @("BLK_Boulder", "SB02_boulder_M_matte"); p02 = @("BLK_Pebble1,BLK_Pebble2,BLK_Pebble3", "P02_pile_matte") }
foreach ($g in $groups.Keys) {
    $out = "$A\review\02_$Stage\$g"
    & $B -b --factory-startup --python "$S\review_render.py" -- --blend $M --out $out --collections LOW --only $groups[$g][0] --views front --ref-cam 0 8 50 --mode silhouette 2>&1 | Select-String "Error|Traceback"
    "== $g"
    & $PY "$S\compose_review.py" --ref "$A\ref\$($groups[$g][1]).png" --render "$out\silhouette_ref.png" --out "$A\review\02_$Stage\compare_$g.png" --measure --gameplay-px 96 | Select-String "IoU|band"
}
