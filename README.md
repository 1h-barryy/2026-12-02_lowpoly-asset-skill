Barry's low-poly Blender skill

This skill builds stylized, flat-shaded environment assets from reference images in headless Blender. It handles trees, rocks, cliffs, ground and border sets. The current workflow exports one FBX per asset for Unity (URP) and checks its size, pivot and geometry budget.

Folder layout

    .claude/skills/lowpoly-env-assets/    Environment modeling workflow and Unity FBX checks
    .claude/skills/blender-image-to-3d/   Supporting Blender scripts, references, templates and evals
    tools/                               Asset generation, review, validation and Unity FBX export

Status: v1, Unity version. A web/GLB version and per-project standards are planned.
