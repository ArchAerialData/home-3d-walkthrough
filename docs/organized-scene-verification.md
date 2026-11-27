# Organized Blender scene verification — 2026-11-24

Later correction: the native lighting proof found that parent-only style exclusions
allowed enabled descendants into Blender renders. The refinement stage fixes
inherited exclusions and adds actual per-style mesh membership checks. Earlier
browser comparisons selected styles independently and remain valid; the earlier
native checks covered flags without establishing effective visibility. See
[refinement verification](refinement-verification.md).

The organized scene preserves the original physical content in all three layouts.
It adds authoring/runtime helpers and independently animates existing supported
doors. It does not apply detail, texture, lighting, or layout upgrades.

## Saved source

- `source/blender/house.blend`, Blender 5.3, packed original images.
- Three View Layers: `style.oxblood_olive`, `style.teal_rust`, `style.sage_sand`.
- Semantic names and room/category collection trees for all 1,985 source nodes;
  immutable `source_id` and original hierarchy provenance retained.
- Embedded texts: original compact manifest, semantic organization/material map,
  unchanged-data fingerprints, and door rig inventory/validation.
- 15 hidden room proxies, 62 source collision proxies, 15 room cameras, original
  spawn, and nine hinge empties. Helpers add no rendered scene content.
- Frame 30 is the exact original open-door state. Frame 0 closes the nine supported
  leaves. Separate actions allow independent control. French-door glass follows
  its original leaf. Seven closed solid-backed panels remain static.

## Evidence

| Check | Result |
|---|---|
| Authoritative HTML SHA-256 | `5a3f10c6d12821d60ce81d42cd3200b6ea9877d0015f65e96639126c1426493a`, unchanged |
| Deterministic provenance replay | All 1,985 nodes match extraction; full geometry arrays, transforms, hierarchy, materials, visibility and variants checked |
| Source meshes / source triangles | 1,786 / 114,533 preserved |
| Source layout mesh counts | Shared 437; Oxblood 445; Teal 483; Sage 421 |
| Numeric geometry and topology | World bounds/vertices, triangle connectivity/winding and source transforms pass, including reopened file |
| Largest world-bounds difference | 0.0000101928711 m (about 0.0102 mm), below 0.1 mm tolerance |
| Local mesh/UV/material fingerprints | Unchanged before/after preparation and after reopening |
| Original images | All 97 packed, dimensions and SHA-256 verified after reopening |
| Native door rigs | Nine independent actions; 11 existing mesh components; 33 closed/midpoint/open component checks pass |
| Exported door clips | Nine pass closed/midpoint/open and independent operation; largest endpoint error 0.0000009284 m; unrelated source matrices unchanged |
| Browser playback controls | Close/open/restore pass with no browser errors; first-frame timestamp edge case corrected and retested |
| Hidden helpers | 15 rooms, 62 collisions, 15 cameras, one spawn; source bounds/groups and style masks verified |
| Active collisions by style | 51 / 52 / 51, matching source runtime indices exactly |
| Matched browser views | 57 (19 cameras × 3 layouts); every visible source inventory and helper contract passes |
| Appearance diagnostic flags | Zero; largest fraction of pixels differing by more than 8/255 in any channel is 0.05034% |
| Largest mean absolute RGB delta | 0.019414 on a 0–255 scale |
| In-app visual inspection | All three matched dollhouse views and original live layouts checked; entry-door control exercised; all poses restored |
| Tests | 111 Python tests, two extraction tests pass |

Generated evidence is under `build/verify/`: `prepared-report.json`,
`prepared-saved-report.json`, `doors-report.json`, `visual-report.json`,
`interaction-report.json`, and the 57 paired screenshots. The semantic mapping and
provenance replay are under `build/organize/`.

The original collision system uses horizontal rectangles. Helper height only
makes them visible during authoring inspection; it is not a new collision rule.
Room footprints retain original label bounds and add the previously unlabeled
hall segment as metadata, without moving walls or other surfaces.

The browser comparison uses the original renderer, camera and lighting behavior,
restoring bump/shadow properties unsupported by glTF. It does not establish native
Blender lighting parity, phone performance, or public delivery. Random source
details are the deterministic extraction realization; an older live session can
have different random leaf/texture details. Original source geometry and code
remain authoritative.

Reproduction and source-update commands are in [README](../README.md); helper and
rig contracts are in [decision 0005](decisions/0005-organized-source-helpers-and-door-rigs.md).
