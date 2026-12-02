# Batch 1 pipeline for one asset (standard in asset-standards.md). All paths absolute.
# usage: & tools\asset_pipeline.ps1 -Asset EN_X -Height 1.2 -Budget 800 [-Stage low] [-Steps build,validate,render,export,roundtrip]
#        props: add -FbxDir output\FBX\Props (asset-standards-props.md §7)
param(
    [Parameter(Mandatory)] [string]$Asset,
    [Parameter(Mandatory)] [double]$Height,
    [Parameter(Mandatory)] [int]$Budget,
    [string]$Stage = "low",
    [string]$FbxDir = "output\FBX",   # relative to the project root, or absolute
    # init_master.py takes one square cell; asset-standards.md grid cell is 6.68 x 6.50 m -> X width (replaces stale 0.62)
    [double]$Cell = 6.68,
    [string]$Steps = "init,build,validate,render,export,roundtrip",
    [string]$Inferred = "",
    [string]$RefCam = "0 50 35",
    [int]$GameplayPx = 96
)
$ErrorActionPreference = "Continue"
$B  = "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
$R  = "C:\1h-barry\机器坏人的program\SandBox"
$S  = "$R\.claude\skills\blender-image-to-3d\scripts"
$A  = "$R\$Asset"
$M  = "$A\${Asset}_master.blend"
$FD = if ([IO.Path]::IsPathRooted($FbxDir)) { $FbxDir } else { Join-Path $R $FbxDir }
$stepList = $Steps.Split(",") | ForEach-Object { $_.Trim() }   # not $steps: PS names are case-insensitive, [string]$Steps would re-join it
New-Item -ItemType Directory -Force "$A\build", "$A\review", "$A\exports", $FD | Out-Null

function Run([string]$label, [string[]]$cmd, [string]$filter) {
    "--- $label"
    & $B -b --factory-startup @cmd 2>&1 | Select-String $filter
    if ($LASTEXITCODE -ne 0) { "!!! $label exit $LASTEXITCODE" }
}

if ($stepList -contains "init" -and -not (Test-Path $M)) {
    Run "init" @("--python", "$S\init_master.py", "--", "--out", $M, "--name", $Asset, "--height", "$Height", "--cell", "$Cell",
        "--cam-elev", "50", "--cam-az", "0", "--cam-dist", "6", "--cam-lens", "35") "MASTER SAVED|Error|Traceback"
}
if ($stepList -contains "build") {
    Run "build $Stage" @("--python", "$A\build\build.py", "--", "--master", $M, "--stage", $Stage, "--target-height", "$Height") "^\[|Error|Traceback|line \d"
}
if ($stepList -contains "validate") {
    Run "validate" @("--python", "$S\validate.py", "--", "--blend", $M, "--collections", "LOW", "--out", "$A\review\validate.json",
        "--budget-tris", "$Budget", "--require-uv") "tris=|WARN|FAIL|  - |Error"
}
if ($stepList -contains "render") {
    $rc = $RefCam.Split(" ")
    Run "render" (@("--python", "$R\tools\review_render_std.py", "--", "--blend", $M, "--out", "$A\review\$Stage", "--collections", "LOW",
        "--views", "front,side,threequarter", "--ref-cam") + $rc + @("--mode", "material", "--gameplay-px", "$GameplayPx")) "Error|Traceback"
    Run "clay" (@("--python", "$S\review_render.py", "--", "--blend", $M, "--out", "$A\review\$Stage", "--collections", "LOW",
        "--views", "front,side,threequarter", "--mode", "clay")) "Error|Traceback"
}
if ($stepList -contains "export") {
    Run "export" @("--python", "$R\tools\export_fbx_unity.py", "--", "--blend", $M, "--out", "$A\exports", "--name", $Asset,
        "--collections", "LOW", "--fbx-dir", $FD, "--inferred", $Inferred) "LODs|FBX delivered|Error|Traceback"
}
if ($stepList -contains "roundtrip") {
    Run "roundtrip" @("--python", "$S\roundtrip.py", "--", "--file", "$FD\$Asset.fbx", "--out", "$A\review\roundtrip",
        "--expect-height", "$Height") "HEIGHT|ERRORS|Error|Traceback"
}
