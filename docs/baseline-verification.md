# Unchanged Blender baseline verification

Verified 2026-11-24 with Blender 5.3.0. This milestone extracts and preserves the original scene; it does not upgrade detail, resolution or lighting.

## Delivered source and scripts

- `source/blender/house.blend` (17,704,008 bytes at verification): packed baseline, covered-porch inspection camera, and three selectable style view layers. Git LFS attributes apply.
- `config/extraction.json`: seed `20261124`, source path and capture configuration.
- `scripts/build/rebuild_baseline.py`: one-command extraction, import, numerical validation and saved-file check after dependency setup.
- `scripts/build/serve_verification.mjs`: local comparison viewer at loopback port 4174 by default.
- `scripts/build/verify_roundtrip.mjs`: reproducible 19-camera x 3-style visual/inventory comparisons.

See the root README for commands and generated-baseline overwrite protection. Existing authored `.blend` files must never be replaced with the baseline overwrite option.

## Numerical preservation

| Check | Result |
|---|---|
| Source nodes / saved source nodes | 1,985 / 1,985 |
| Meshes | 1,786 |
| Triangles | 114,533 |
| Shared meshes (before variant wall visibility) | 437 |
| Oxblood & Olive style meshes | 445 |
| Teal & Rust style meshes | 483 |
| Sage & Sand style meshes | 421 |
| Original materials captured | 271 (256 mesh materials, 15 label materials) |
| Original texture instances / canvas images | 137 / 97 |
| Packed source images checked after reopening | 97, all hashes and dimensions match |
| Maximum mesh bounds coordinate error | 0.0000101929 m, approximately 0.0102 mm |
| Allowed floating-point conversion tolerance | 0.0001 m (0.1 mm) |

Checks include unique source IDs, hierarchy, object transforms (light positions plus preserved light metadata), world vertices, world bounds, triangle counts/connectivity/winding, original image hashes, units and three style view-layer exclusions. The saved-file check repeats geometry validation after reopening, temporarily evaluating excluded layouts without saving changes. Independent extraction review also checked exported positions, normals, UVs, material assignments and original image pixels/texture transforms.

The immutable local HTML SHA-256 remains `5a3f10c6d12821d60ce81d42cd3200b6ea9877d0015f65e96639126c1426493a`. `git diff -- reference/` is empty.

## Visual preservation

The verification viewer renders the seeded original beside the **Blender-exported** geometry and PBR materials, at identical camera and renderer settings. It compares 15 room/site-area views, two dollhouse angles and two exterior views for each style.

- 57/57 per-view visible-object inventories pass.
- No browser errors or diagnostic appearance flags.
- Worst view: 0.0532% of pixels differ by more than 8/255 in any RGB channel.
- Maximum per-view mean absolute RGB difference: 0.012862 on a 0-255 scale.
- Live in-app original visually cross-checked in all three layouts; local side-by-side dollhouse views and an interior kitchen view inspected visually.

The pixel threshold is diagnostic, not a substitute for geometry validation. The source's same lighting/cameras are used, and bump maps, shadow flags and other render properties omitted by glTF are explicitly restored in the proof viewer. Imported PBR textures/color/roughness/metalness remain intact. This proves the baseline asset roundtrip under matched rendering; it does not claim identical native Blender lighting or final production/mobile readiness.

## Reproducible generated evidence

All files below are generated under ignored `build/` and reproducible using README commands:

- `build/extract/validation.json`: full source inventory and GLB export checks.
- `build/extract/manifest.json`: exact captured source geometry, transforms, materials, runtime data and source hash.
- `build/verify/blender-report.json`: import geometry and topology checks.
- `build/verify/saved-blend-report.json`: reopened artifact, packed-image, metadata, layout and repeated geometry checks.
- `build/verify/visual-report.json`: all 57 camera/style comparisons and pixel diagnostics.
- `build/verify/screenshots/`: 57 labeled side-by-side PNGs.

Validation: `python -m pytest` -> **83 passed**; `npm run test:extract` -> **2 passed**; `git diff --check` passes.

## Scope and next work

The original uses fresh randomness for some foliage and textures every load. This baseline preserves a deterministic execution of that source, not the random state of an earlier unseeded browser tab. Unsupported label/light semantics, collisions, fan motion settings and camera data are preserved in the embedded manifest and original packed images. Geometry is not dropped to work around glTF limitations.

Objects retain provisional `source.<kind>.<id>` names. Semantic object/room organization, room-footprint/collision proxy meshes and door rigs remain upcoming work. The original textures and object detail are intentionally retained here. Later enhancements must preserve source identity, dimensions, placements and style membership and repeat the relevant comparisons.

This is a local verification milestone. No public site has been deployed and no phone performance claim is made.
