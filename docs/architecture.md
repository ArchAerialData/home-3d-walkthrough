# Architecture

## Pipeline

| Stage | Tool | Input | Output | Location |
|---|---|---|---|---|
| 0. Extract | headless Chromium + three.js r128 `GLTFExporter` | instrumented build copy of original HTML | `build/extract/` GLBs + source/style/runtime manifest + comparison views | `scripts/build/` |
| 1. Import and organize | Blender 5.3 (`bpy`) | extracted GLBs + source manifest | `source/blender/house.blend` (rooms/collections/names per `conventions.md`) | `scripts/blender/` |
| 2. Author | Blender, by hand or agent scripts | `house.blend` | `house.blend` with detailed geometry, procedural materials, door rigs, lights, cameras | `source/blender/` |
| 3. Bake | Blender Cycles bake | procedural materials | PNG maps: base color, ORM (occlusion/roughness/metallic), normal | `assets/textures/baked/` |
| 4. Export | Blender glTF exporter | `house.blend` + baked maps | `build/export/` shared house + per-style assets and manifest | `scripts/blender/` (planned) |
| 5. Optimize | `@gltf-transform/cli` | exported assets + manifest | `build/web/` mobile/high-quality tiers (KTX2 textures, meshopt geometry) | `scripts/build/` (planned) |
| 6. View | three.js app | optimized `.glb` | static site | `web/` (planned) |

Stage 0 bootstraps production authoring and provides a reproducible fidelity baseline. After `house.blend` exists, it is the editable production source and stages 3-5 are re-run on every change. The preserved HTML remains authoritative for layout/content even then; see [decision 0003](decisions/0003-fidelity-mobile-public-delivery.md).

The bootstrap must explicitly capture hidden styles, source IDs/transforms/bounds, room/collision data, roof/fan membership, material mapping and cameras, not just visible meshes. Freeze procedural randomness in the build copy and validate the full glTF-import axis/unit chain. No detail work precedes an unchanged import's numerical and matched-view parity checks.

## Formats and why

- **`.blend` (authoring):** full fidelity, procedural materials, modifiers, non-destructive work.
- **glTF 2.0 binary `.glb` (delivery):** the web standard, loaded natively by three.js, Babylon.js, `<model-viewer>`, and most engines. Supports PBR metal/roughness materials, node hierarchy, named nodes, custom properties (`extras`), cameras, punctual lights (`KHR_lights_punctual`), and animations.
- **PNG (baked maps, lossless master):** kept in `assets/textures/baked/` at full resolution (2K-4K).
- **KTX2 / Basis Universal (web textures):** GPU-compressed, much smaller GPU memory than PNG/JPEG. Generated only in `build/`; never edited.
- **Meshopt (web geometry):** selected delivery compression, generated only in `build/`. Validate precision and protect source IDs, door pivots, animations and variant boundaries during optimization.
- **Optional `.usdz`:** possible later for iOS AR Quick Look; not planned yet.

## What survives glTF export

| Survives | Does not survive (must be baked, applied, or replaced) |
|---|---|
| Mesh geometry, UVs, vertex colors | Procedural shader node trees (noise, voronoi, wave, etc.) |
| Principled BSDF with image textures (base color, metallic, roughness, normal, occlusion, emission, alpha, transmission, clearcoat, sheen, specular via extensions) | Unapplied modifiers (the exporter can apply them; check the export setting) |
| Object transforms and parent/child hierarchy | Drivers, constraints (bake to keyframes first) |
| Object names and custom properties (exported as `extras`) | Unrealized Geometry Nodes instances |
| Keyframed object transforms (door open/close) | Cycles-only features: volumetrics, displacement, light linking |
| Cameras, point/spot/sun lights | World/HDRI lighting (ship the HDRI separately as an environment map) |

So materials are authored procedurally in Blender and **baked** to image maps before export. Lighting quality on the web comes from an HDRI environment map plus optionally baked lightmaps or ambient occlusion, not from Blender lights alone.

The first material pass generates deterministic technical normal/ORM image maps
directly inside Blender, with no procedural shader dependency in the exported
material. Original albedo images and shader branches are preserved in the packed
source. Phone/desktop derivatives are generated without resaving over the masters.
See [decision 0006](decisions/0006-source-faithful-pbr-material-pass.md) for the
shared profile layout, UV contract, protected material inputs, and the local r128
comparison adapter. Full lighting bakes and production KTX2 optimization remain
separate stages.

The next material/lighting stage uses registered 2K albedo replacements on selected
existing surfaces. It retains every original image and changes only declared image
bindings, existing light calibration, the World environment and render settings.
Its complete recipe, protected-state fingerprints and file hashes are embedded in
the Blender source. `scripts/build/refine_scene.py --export-only` re-exports this
saved source without resaving it, then reopens and validates it and both delivery
tiers. The separately delivered HDR and JSON lighting recipe are required companions
to the GLB. The QA renderer implements contact shading with a half-resolution pass
and a composite pass; this is not a baked lighting map or the production renderer.
See [decision 0007](decisions/0007-registered-albedo-and-daylight.md).

## Interactivity contract (Blender -> viewer)

The viewer finds interactive things **by name and custom property**, not by position. This is why `conventions.md` is binding.

- Doors: an empty named `door.<room>.<n>.pivot` at the hinge, with the door leaf parented to it. A glTF animation clip named `door.<room>.<n>.open` rotates the pivot from closed (0) to open. The viewer plays it forward or backward on click.
- Rooms: one invisible floor-footprint mesh per room named `room.<room_id>` with a custom property `label` holding the display name. Used for "which room am I in" and dollhouse labels.
- Collisions: simplified box meshes in the `collision` collection, named `col.<...>`, hidden in the viewer.
- Staging styles: a shared house asset plus separately loaded `style.<style_id>` assets and a manifest for geometry, material overrides, visibility and collisions. Shared content must be identical across variants. Switch visual and collision state together when loading completes. Share common textures/resources and safely dispose unused ones.
- Roof/ceilings: collection `roof`, hidden in dollhouse view. Also preserve the source `roofG` visibility behavior for its light/fan descendants through grouping or metadata.
- Spawn point and room cameras: empties named `spawn.default` and `cam.<room_id>`.
- Existing door panels: retain the full source inventory; some closet/pantry fronts remain static because the original contains no usable interior. Source-matched initial door poses and rig endpoints are required by decision 0003.
- Provenance: stable `source_id` mappings remain available even when detailing or batching changes mesh topology. Never optimize across interaction/style boundaries in a way that breaks behavior or makes missing content untraceable.

## Web viewer (planned)

- A pinned current three.js (ES modules, Vite, initial WebGL2 baseline); static output published through ChatGPT Sites with public anonymous access. Remains portable to other static hosts. Extraction retains a separate r128 dependency for source compatibility.
- Loads assets with `GLTFLoader`, `KTX2Loader`, and `MeshoptDecoder`; bundle the decoders/workers with the site. Load only the shared house and initial Oxblood & Olive style before first interaction, then other styles and higher quality on demand.
- Phone-first touch walk/look, room navigation, dollhouse orbit/pinch, room labels, style selection and existing-door interaction. Support desktop keyboard/mouse too. The source UI layout and exact control tuning may change.
- Baked PBR maps, selective static lighting, adaptive pixel ratio/effects and texture tiers. Optional lightmaps need explicit export/viewer support; no assumption that a Cycles render automatically survives glTF. Avoid shared bakes with moving-door or style-specific shadows.
- Follow the roadmap's provisional 30 fps floor/60 fps goal and 15 MB first-playable transfer target. Measure GPU/decoded texture memory, draw calls, visible triangles, decoding, loading and style-switch peaks independently. Never meet a budget by deleting scene content.
- Validate a small public asset-delivery build before extensive detailing. Final acceptance includes signed-out access, real iPhone Safari/Android Chrome testing, portrait/landscape, touch controls, background/resume and recovery states. No server rendering or visitor account is required.
