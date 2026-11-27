# Conventions (binding)

These rules are what lets the Blender file, the exported `.glb`, and the web viewer agree. Change them only with a decision record in `docs/decisions/`.

## Units

- **Blender internal unit: meters**, `unit_settings.scale_length = 1.0`. glTF requires meters, so 1 Blender unit = 1 m = 1 glTF unit, with no scaling on export.
- **Display in feet** is allowed for convenience: set the scene to `system = 'IMPERIAL'`, `length_unit = 'FEET'`, `scale_length = 1.0`. Blender still stores meters internally, so this does not change exported values.
- The original HTML is in **international feet** (not US survey feet): 1 ft = **0.3048 m exactly**. Use `walkthrough.units.FT_TO_M`; never type the constant by hand.

## Axes

Three frames are involved. Always convert through `walkthrough.units`.

| Frame | +X | +Y | +Z | Handedness | Units |
|---|---|---|---|---|---|
| Original HTML (three.js scene) | North | Up | East | right | feet |
| **Blender (project standard)** | **East** | **North** | **Up** | right | meters |
| glTF / three.js viewer (after Blender export with +Y up) | East | Up | South | right | meters |

- Original HTML -> Blender: `(x, y, z)_html -> (z, x, y)_blender * 0.3048`. This is a proper rotation (determinant +1), so nothing is mirrored. Function: `walkthrough.units.html_to_blender`.
- Blender -> glTF: the stock Blender glTF exporter with "+Y Up" maps `(X, Y, Z) -> (X, Z, -Y)`. Function: `walkthrough.units.blender_to_gltf`.
- The Blender frame is chosen to match the GIS/survey ENU convention (X east, Y north, Z up) so plans and site data can be overlaid without rotation. See `decisions/0002-coordinate-frames.md`.
- **Origin:** the original HTML origin (0,0,0) maps to Blender origin. The house is not georeferenced. If a real-world position is needed later, store it as scene custom properties (`geo_crs`, `geo_origin_e`, `geo_origin_n`, `geo_rotation_deg`), never by moving the geometry far from the origin (float precision).

## Object naming

Lowercase ASCII, dot-separated segments, each segment `[a-z0-9_]+`. Validated by `walkthrough.naming.validate_name`.

| Kind | Pattern | Example |
|---|---|---|
| Room footprint | `room.<room_id>` | `room.primary_bedroom` |
| Door pivot (hinge empty) | `door.<room_id>.<n>.pivot` | `door.primary_bedroom.1.pivot` |
| Door leaf (mesh, child of pivot) | `door.<room_id>.<n>.leaf` | `door.primary_bedroom.1.leaf` |
| Door animation action / glTF clip | `door.<room_id>.<n>.open` | `door.primary_bedroom.1.open` |
| Wall | `wall.<ext\|int>.<n>` | `wall.ext.3` |
| Window | `window.<room_id>.<n>` | `window.living.2` |
| Floor / ceiling | `floor.<room_id>.<n>`, `ceiling.<room_id>.<n>` | `floor.living.1` |
| Roof | `roof.<n>` | `roof.1` |
| Trim | `trim.<room_id>.<n>` | `trim.living.1` |
| Site item without a room | `site.<item>[.<n>]` | `site.tree.1` |
| Fixture or furniture | `<category>.<room_id>.<item>[.<n>]` | `furn.living.sofa`, `fix.kitchen.faucet` |
| Collision proxy | `col.<anything>` | `col.wall.ext.3` |
| Camera | `cam.<room_id>` | `cam.kitchen` |
| Spawn point | `spawn.<name>` | `spawn.default` |
| Provisional baseline import | `source.<kind>.<id>` | `source.mesh.000123` |
| Source hierarchy group/light metadata | `group.<segments>` | `group.living.sofa.000479` |
| Surface spanning multiple rooms | `surface.<item>.<n>` | `surface.main_oak_floor.000118` |
| Original room-label metadata | `label.<room_id>` | `label.living` |

`<room_id>` values come from `walkthrough.naming.ROOMS` (derived from the original HTML). Add new rooms there first.

Categories: `furn` (movable furniture), `fix` (fixtures: plumbing, lights, built-in appliances), `cab` (cabinetry and counters), `deco` (art, plants, small decor), `site` (outdoor: landscaping, paving, fences).

Preserve a stable `source_id` mapping from the original scene through import, detailing, and optimization. Semantic names may improve; source identity and variant membership must remain traceable. Baseline import kinds are `scene`, `group`, `mesh`, `sprite`, `light`, `object`, and `camera`; these provisional names are permitted by [decision 0004](decisions/0004-deterministic-baseline-import.md) until semantic organization. The validator uses full-string matching.

Organized objects carry `semantic_name` and an embedded source-to-authoring mapping.
Shared surfaces spanning rooms use `surface.*` with affected-room metadata rather
than assigning the whole surface to one room. Original hierarchy remains intact
except for explicitly recorded source components parented to door pivots (decision
[0005](decisions/0005-organized-source-helpers-and-door-rigs.md)).

## Collections (top level in the .blend)

```
structure      floors, walls, ceilings, windows (glass + frames), trim
roof           roof, ceiling beams: hidden in dollhouse view
doors          door pivots and leaves
fixtures       cabinetry, plumbing, built-in lights and fans
style.<id>     style-specific furniture, decor, finishes and structural differences
site           yard, porch, patio, carport, landscaping
rooms          invisible room footprints (export, hidden in viewer)
collision      collision proxies (export, hidden in viewer)
cameras        room cameras and spawn empties
_work          scratch: never exported
```

Shared collections contain only content verified identical across all three styles. Export style-dependent wall visibility, collisions, and material overrides with the style manifest; never interpret a style as only a palette swap. Preserve the source's `roofG` hide-in-dollhouse membership, including its lights/fans, through export metadata or equivalent grouping.

Room subcollections may nest under these roots. `structure.kitchen_wall_a` is
nested under `structure` and active only in Oxblood & Olive. Style masks use bits
1/2/4; shared content uses 7. Non-rendered room/collision/camera/spawn helpers carry
`helper_kind` and `viewer_hidden=true`; this rule must not hide door-pivot descendants.
Collision helpers retain the source's 2-D bounds; their vertical extrusion is
display-only. The original seven static panels are inventoried without animation.

Collection style masks are inherited: intersect each collection's mask with all
ancestor masks and explicitly exclude every inactive descendant in each view
layer. Parent exclusion alone is insufficient in the verified Blender 5.3 scene.
Check actual included, visible and renderable source-mesh membership for each
style, in addition to checking collection flags.

## Materials

- Name: `mat.<surface>[.<variant>]`, for example `mat.floor.oak`, `mat.wall.paint.cream`, `mat.tile.subway`.
- Author with Principled BSDF. Procedural nodes are fine in Blender, but every exported material must end up as image textures after baking (see `architecture.md`).
- Baked maps go to `assets/textures/baked/<material_name>/` as `basecolor.png`, `orm.png` (R=occlusion, G=roughness, B=metallic, matching glTF), `normal.png` (OpenGL convention, +Y up, which is glTF's).
- Default bake resolution 2048; 4096 for large hero surfaces (floors, feature walls). Tileable materials use a texel density target of roughly 512 px/m (about 1024 px per 2 m tile) unless a decision record says otherwise.
- Color: base color maps are sRGB; ORM and normal maps are non-color/linear.
- These are authoring/bake master resolutions. Mobile delivery may use smaller derived maps and KTX2 compression while retaining the same surface identity, palette, pattern, and texture scale. See decision 0003 for provisional budgets.
- First material pass: decision [0006](decisions/0006-source-faithful-pbr-material-pass.md) preserves the original albedo, UVs and material assignments. Shared 2K normal/ORM masters live in `assets/textures/baked/pbr/<profile>/`; nine profiles cover eight surface families. Source-derived microdetail repeats are explicit in the plan; uniform world-space texel density is not yet implemented. Delivery defaults are 256px phone and 1024px desktop detail maps. Do not replace the packed masters with those derivatives.
- Registered albedo refinement: decision [0007](decisions/0007-registered-albedo-and-daylight.md) permits only the planned image substitutions on 88 existing materials. Retain original packed images, all UVs and shader factors. The 52 replacement 2K masters protect original patterns, edges, hue and alpha; new luminance detail is bounded and locally zero-mean. Mobile/desktop sizes are explicit per image in the embedded plan. No displaced geometry or invented seams/patterns.
- Natural detail: decision [0009](decisions/0009-natural-surface-detail.md) adds opaque leaf/bark/grass maps and registered oak/block/deck normal/roughness response on eight explicitly listed materials. Retain every prior stage report and original UV0. Only the200 listed foliage/bark meshes receive an additional `detail.surface` UV layer, with affine coordinates recorded from original bounds. Preserve UV0 layer order and active/render/clone flags. No slot reassignment, displacement, cutout opacity, new objects or source geometry changes. Source-palette mean linear RGB and opaque alpha are independently checked. New image provenance uses `detail_*`, never duplicate original `source_image_id` properties.

## Botanical model refinement

Decision [0010](decisions/0010-botanical-geometry.md) records the user's later
authorization to replace blob foliage with individual leaves and connected
branches. Its explicit 86 foliage and ten trunk exceptions supersede the earlier
no-topology-change rule for those components only. Preserve object identities,
transforms, plants, pots and all staging membership. Validate original foliage
and combined whole-plant envelopes; retain the old mesh datablocks. Every other
source mesh remains exact. The botanical stage adds one shared opaque material
and three atlas maps; it does not use transparent billboard foliage.

## Additional presentation: Caillou's Plan

Decision [0011](decisions/0011-caillou-tv-presentation.md) authorizes a separate
default presentation based on original style 0. Do not renumber the original
style IDs, masks or collision membership. The user's later temporary
Caillou-only instruction sets `presentations.singleDisplay=true`: hide layout
choices and route URL/API selections to Caillou. Clearing that flag restores
the original styles and numeric `0`/`1`/`2` links without changing assets.

The version-6 presentation visually replaces frame `source.mesh.000531` and
screen `source.mesh.000532`. Author/export the TV as a separate Blender asset;
keep the house source and base GLB unchanged. Width and height scale by 1.70
about HTML bottom `y=3 ft` and center `z=16.6 ft`; depth is unchanged, with
`0.015 ft` forward clearance. Restore the original pair when original style 0 is enabled again.
The GTA VI screen image is sRGB and retains source/copyright attribution under
`assets/textures/source/caillou-tv/`. This scoped exception does not relax
original-layout fidelity or authorize other object changes.

The version-6 Caillou-only armchair move is a further explicit placement
exception under decision 0011. Group `source.group.000503` and exactly meshes
`source.mesh.000504`–`source.mesh.000513` receive the saved Blender-authored
world translation `[-0.6993716955184937, 0, 0.5890727043151855]` in glTF meters.
Reuse their geometry/materials; retain child transforms and exclude that root
from static batching. Add only the geometry-derived `caillou.armchair` footprint;
restore exact original transforms and remove the footprint for original layouts.
The console is already centered and remains unchanged. Native/reopened and
runtime checks are recorded in `caillou-verification.md`.

Decision [0012](decisions/0012-caillou-furniture-and-bottles.md) authorizes a
subsequent Caillou-only revision: hide the green round ottoman, shift the chair,
floor lamp and round table left toward the sofa, replace the cup with a
Smirnoff Ice bottle and add four hidden bottles. The native/reopened records
bind 15 translated source meshes, hidden ottoman `.000502` and cup `.000516`,
and five bottles; exact deltas and identities are in `caillou-verification.md`.
Local/public browser and visual acceptance plus version-7 publication pass.
This exception supersedes the preceding Caillou chair position;
original layouts, the console, house source and base GLB remain unchanged.

Keep removal-only source IDs, replacement source IDs and newly added overlay
IDs distinct. New overlay objects must not reuse original `source_id` values.
Reused furniture receives absolute world translations measured from the
immutable base, never incremental deltas accumulated from a prior presentation.
Record every affected descendant and exclude moved/hidden objects from static
batching. Restore original transforms, visibility and collision lists when an
original layout is enabled. Derive any changed or additional collision footprint
from the authored geometry; do not invent source collider indices. Keep native
sources, material/image provenance and exact export hashes alongside the new
verification record. No acceptance or publication is implied by this authorization.

## Refined lighting

Decision [0014](decisions/0014-caillou-exterior-doors.md) separately authorizes
Caillou-only wooden/clear-center replacements for the French entry source pairs
`.000131`/`.000132`, `.000133`/`.000134` and patio leaf `.000178`. Author the
supplement in its own Blender 5.3 file, with overlay IDs and bindings to existing
`door.entry.1`, `door.entry.2`, `door.dining.1` pivots at the original open pose.
Existing source animation and collision geometry remain authoritative. No other
door, opening or original-layout geometry changes; laundry `.000206` is excluded.

Decision [0013](decisions/0013-rendering-clarity-depth.md) adds a bounded delivery
and renderer clarity pass. Keep the accepted house/presentation geometry,
transforms, UVs, patterns and collision membership unchanged. Higher-detail
images come from verified native exports and retain exact material/UV bindings;
do not call image upscaling added source detail. The bottle label is delivered
at its native size with lossless encoding. Record image and asset provenance.

The renderer uses a stable viewport/DPR policy with hard 1.6-million-pixel phone
and 5-million-pixel desktop targets, plus GPU dimension limits. FXAA must leave
low-contrast detail untouched; tone mapping/color space stay at the existing
final output stage. Only individually verified coplanar opening surfaces may
receive the recorded render-material depth bias. Geometry/transform tolerances
must not be relaxed, and a global bias is outside this correction's scope.

- `config/refined-lighting.json` records the native Blender calibration and web daylight recipe. Preserve every existing light position and all original cameras. Only the existing sun may rotate to aim at its original HTML target; never add scene fixtures.
- Pack the project-authored World EXR in Blender; deliver its equivalent directional HDR separately because glTF does not contain World lighting. Renderers use different light units, so validate their calibrated settings separately.
- The QA viewer uses one shadow key, environment reflections and optional half-resolution contact shading. These effects must remain quality-switchable for the production phone viewer. Do not bake moving doors or style-specific shadows into shared albedo.

## Animation

- Single-hinge door clips: frame 0 = closed, frame 30 = source-matched open pose, 30 fps (1.0 s). Rotation on the pivot's local Z (Blender up) only. Store the signed open angle in `open_deg`, derived from the original leaf pose/hinge; the original perpendicular leaves use a 90-degree magnitude, not a generic 95-degree default. Preserve the original open pose for visual comparisons and initial presentation (decision 0003).
- One action per door, named exactly like the clip. Use "Export: actions as separate clips" so the viewer can play each door independently.
- No drivers or constraints in exported objects.
- The seven helper-generated leaves are not the full inventory: preserve the French-entry pair and closet/pantry/bifold panels too. Panels backed by solid geometry remain static unless opening them can preserve the source without inventing interiors. Folding/sliding rigs need a specific contract before implementation; do not force them onto a single-hinge rig.
