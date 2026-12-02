# Turnaround silhouette gate: render the asset at az 0/90/180/270 and compare with <PREFIX>_turn_XXX_matte.png
param([Parameter(Mandatory)][string]$Asset, [Parameter(Mandatory)][string]$Prefix, [string]$El = "8", [string]$Lens = "50")
$B  = "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
$PY = "C:\Program Files (x86)\Steam\steamapps\common\Blender\5.2\python\bin\python.exe"
$env:PYTHONPATH = "C:\Users\barryy\AppData\Local\Temp\claude\af5bd797c9f8aee7\585d8c1c-a033-4685-8cf8-2d20ff84d82e\scratchpad\pylib"
$R  = "C:\1h-barry\机器坏人的program\SandBox"
$S  = "$R\.claude\skills\blender-image-to-3d\scripts"
$A  = "$R\$Asset"
foreach ($az in "000", "090", "180", "270") {
    $out = "$A\review\gate\az$az"
    & $B -b --factory-startup --python "$S\review_render.py" -- --blend "$A\${Asset}_master.blend" --out $out --collections LOW --views front --ref-cam ([int]$az) $El $Lens --mode silhouette 2>&1 | Select-String "Error|Traceback"
    $m = & $PY "$S\compose_review.py" --ref "$A\ref\${Prefix}_turn_${az}_matte.png" --render "$out\silhouette_ref.png" --out "$A\review\gate\compare_$az.png" --measure --gameplay-px 96
    "az $az  " + (($m | Select-String "IoU") -join " ")
    ($m | Select-String "band") -join " "
}
