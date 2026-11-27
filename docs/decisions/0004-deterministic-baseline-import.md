# 0004: Deterministic extraction and an unchanged Blender baseline

- Status: accepted
- Date: 2026-11-24
- Scope: extraction/import and verification only; no visual upgrades.

## Decision

Execute an instrumented **build copy** of the original HTML with pinned three.js r128 and headless Chromium. The original HTML is never modified. The tracked extraction configuration fixes a random seed before the engine/source execute and freezes animation time at zero. This creates a repeatable realization of the original procedural scene, including the original random foliage, artwork and texture generators. It does not reproduce the random state of a previously loaded live browser session.

Export every mesh, including hidden staging/roof groups, with stable traversal-based source IDs. Capture all nodes, local geometry, transforms, material/texture mapping, hierarchy, original visibility and runtime data in a JSON manifest. Capture original canvas images, including bump maps and label sprites. The detached source camera, collisions, fan motion settings and style switches are explicitly recorded rather than assumed to survive GLB export.

The bootstrap GLB retains the original HTML frame and numeric feet so it can be checked against that source directly. This intermediate file is **not a production meter-based glTF deliverable**. Blender's stock import maps `(x,y,z)` to `(x,-z,y)`; a subsequent +90-degree rotation around Blender Z and uniform `FT_TO_M` scale yields project ENU `(z,x,y) * FT_TO_M`. Correct only imported roots, never apply the conversion again to every child. Final Blender exports use the conventional meter-based glTF frame from decision 0002.

The importer must fail on missing/duplicate/unidentified meshes, broken source hierarchy, changed vertex positions/bounds or triangle counts. Compare transformed source vertices in Blender world space, independent of vertex order and seam splitting, within **0.0001 m (0.1 mm)** for floating-point conversion. This tolerance permits serialization error, not design changes. Validate triangle connectivity/winding separately where available, since point sets and counts alone cannot prove topology.

Keep source meshes separate and unchanged. No welding, cleanup, decimation, remodelling or detail/material upgrades occur in this baseline stage. Preserve unsupported sprite/ambient/hemisphere nodes as named metadata empties and pack their original images/data into the `.blend`. Preserve source materials and auxiliary maps; later baking must handle glTF-unsupported bump semantics. Native Blender lighting is not claimed to be pixel-identical to the original renderer.

## Naming and organization

Until semantic authoring names are assigned, imported objects use **`source.<kind>.<id>`**, with kind `scene`, `group`, `mesh`, `sprite`, `light`, `object` or `camera`. Material names use `mat.source.<id>`. Every object retains its immutable `source_id` custom property when renamed later. This is a deliberate baseline naming exception, not a replacement for semantic production naming.

Extend structural naming with `floor.<room>.<n>`, `ceiling.<room>.<n>`, `roof.<n>`, `trim.<room>.<n>` and unscoped site objects `site.<item>[.<n>]`. Retain existing room-scoped site names. Require full-string name matching, including rejecting trailing newlines.

Organize source variant groups into three `style.<id>` collections and matching Blender view layers. Preserve `wallA` in `structure.kitchen_wall_a` and exclude it in the two layouts that omit it. Preserve roof membership. Shared objects not yet semantically classified can remain in `structure`; do not infer a misleading object identity just to produce a prettier name. The later organization milestone assigns semantic rooms/categories and collision/room proxy objects from the captured data.

## Verification and reproducibility

After import, export a verification GLB from Blender and compare it with the deterministic original in the same r128 browser renderer, at matching cameras and across all three layouts. Reuse source lighting and explicitly restore unsupported renderer properties (such as bump maps and shadow flags). Keep imported PBR textures/colors/roughness/metalness intact so this can reveal roundtrip differences. Label this scope honestly: it verifies the asset roundtrip, not final production lighting, new viewer behavior, or phone performance.

Use numerical reports plus matched visual comparisons; neither alone is sufficient. The live in-app original remains a visual sanity reference for overall geometry/layout while deterministic source views make exact repeatable comparisons possible.

All generated reports, GLBs and screenshots go under `build/`. The `.blend` is packed and stored under `source/blender/` using the existing Git LFS rule. The baseline command refuses to overwrite an existing source `.blend` unless the user explicitly invokes the generated-baseline overwrite flag; this protects later authored changes.
