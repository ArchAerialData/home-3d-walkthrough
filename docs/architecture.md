# Architecture

## Pipeline

| Stage | Tool | Input | Output | Location |
|---|---|---|---|---|
| 0. Extract | headless Chromium + three.js `GLTFExporter` | `reference/original-walkthrough/index.html` | `build/extract/original.glb` | `scripts/build/` (planned) |
| 1. Import and organize | Blender 5.3 (`bpy`) | `original.glb` | `source/blender/house.blend` (rooms/collections/names per `conventions.md`) | `scripts/blender/` (planned) |
| 2. Author | Blender, by hand or agent scripts | `house.blend` | `house.blend` with detailed geometry, procedural materials, door rigs, lights, cameras | `source/blender/` |
| 3. Bake | Blender Cycles bake | procedural materials | PNG maps: base color, ORM (occlusion/roughness/metallic), normal | `assets/textures/baked/` |
| 4. Export | Blender glTF exporter | `house.blend` + baked maps | `build/export/house.glb` | `scripts/blender/` (planned) |
| 5. Optimize | `@gltf-transform/cli` | `house.glb` | `build/web/house.glb` (KTX2 textures, meshopt or Draco geometry) | `scripts/build/` (planned) |
| 6. View | three.js app | optimized `.glb` | static site | `web/` (planned) |

Stage 0 is a one-time bootstrap. After `house.blend` exists, it is the source of truth and stages 3-5 are re-run on every change.

## Formats and why

- **`.blend` (authoring):** full fidelity, procedural materials, modifiers, non-destructive work.
- **glTF 2.0 binary `.glb` (delivery):** the web standard, loaded natively by three.js, Babylon.js, `<model-viewer>`, and most engines. Supports PBR metal/roughness materials, node hierarchy, named nodes, custom properties (`extras`), cameras, punctual lights (`KHR_lights_punctual`), and animations.
- **PNG (baked maps, lossless master):** kept in `assets/textures/baked/` at full resolution (2K-4K).
- **KTX2 / Basis Universal (web textures):** GPU-compressed, much smaller GPU memory than PNG/JPEG. Generated only in `build/`; never edited.
- **Meshopt or Draco (web geometry):** geometry compression, generated only in `build/`.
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

## Interactivity contract (Blender -> viewer)

The viewer finds interactive things **by name and custom property**, not by position. This is why `conventions.md` is binding.

- Doors: an empty named `door.<room>.<n>.pivot` at the hinge, with the door leaf parented to it. A glTF animation clip named `door.<room>.<n>.open` rotates the pivot from closed (0) to open. The viewer plays it forward or backward on click.
- Rooms: one invisible floor-footprint mesh per room named `room.<room_id>` with a custom property `label` holding the display name. Used for "which room am I in" and dollhouse labels.
- Collisions: simplified box meshes in the `collision` collection, named `col.<...>`, hidden in the viewer.
- Staging styles: collections `style.<style_id>`, each exported as a separate node group the viewer toggles. Whether that is one `.glb` with all styles or one `.glb` per style is an open question (see `roadmap.md`).
- Roof/ceilings: collection `roof`, hidden in dollhouse view.
- Spawn point and room cameras: empties named `spawn.default` and `cam.<room_id>`.

## Web viewer (planned)

- three.js (ES modules, Vite dev server and build), output is static files for any host (GitHub Pages, Netlify, Cloudflare Pages, S3).
- Loads the `.glb` with `GLTFLoader` plus `KTX2Loader` and `MeshoptDecoder` (or `DRACOLoader`).
- Re-implements the original controls: walk mode (WASD, mouse look, touch joystick), dollhouse orbit, room label, style buttons.
- Adds door click-to-toggle and anything else on the roadmap.
