# Scripts

| Folder | Runs in | Purpose |
|---|---|---|
| `blender/` | Blender 5.3 (`blender --background --python <script>` or the `bpy` wheel) | Import, organize, rig doors, bake, export |
| `build/` | Plain Python 3.11+ or Node 20+ | Extract from the reference HTML, optimize `.glb`, validate, environment checks |

Rules:
- Scripts take repo-relative paths from `walkthrough.paths`, never absolute paths.
- Scripts write only to `build/`, `source/blender/`, `assets/textures/baked/`, or `assets/hdri/`, and say which in their docstring.
- Every script must be safe to re-run (idempotent).

## Existing

| Script | Status |
|---|---|
| `build/check_env.py` | working: reports Python, `bpy`, Blender, Node, Git, Git LFS |
| `build/extract_original.mjs` | executes a seeded build copy with pinned r128, captures all styles/metadata/images and exports a bootstrap GLB |
| `build/capture_original.js` | browser-side inventory instrumentation, loaded only by the generated source copy |
| `build/rebuild_baseline.py` | discovers Blender 5.3 and runs extraction/import; protects existing source files from accidental overwrite |
| `blender/import_original.py` | imports, applies project units/axes, validates every source mesh and hierarchy, packs images, saves baseline/view layers, exports verification GLB |
| `blender/check_saved_baseline.py` | reopens the saved baseline and checks numerical geometry, packed image hashes, embedded metadata and all style view layers |
| `build/serve_verification.mjs` | loopback-only, read-only matched-camera comparison viewer |
| `build/verify_roundtrip.mjs` | checks all 19 cameras x 3 styles and writes paired screenshots/pixel diagnostics |
| `build/capture_semantics.mjs` | replays the seeded source and records builder/material provenance only after exact extraction parity |
| `build/prepare_scene.py` | reproduces a separate candidate and runs all checks; optional safe replacement of generated production source |
| `blender/prepare_scene.py` | semantic names/collections, hidden room/collision/camera/spawn helpers, unchanged-data fingerprints, organized GLB and candidate |
| `blender/door_rigs.py` | nine source-derived hinge rigs and independent actions; numeric endpoint/midpoint/isolation validation |
| `blender/check_prepared_scene.py` | reopened organized-source check: helpers, all source data, styles, packed images, and door rigs |
| `build/verify_interactions.mjs` | exercises actual exported clips, their independent component bounds and UI playback; validates helper contracts |
| `build/upgrade_materials.py` | builds/validates the first PBR candidate; optional verified source replacement or export-only |
| `blender/material_maps.py` | deterministic periodic 2K technical normal/ORM recipes; no albedo or geometry edits |
| `blender/upgrade_materials.py` | applies declared shaders, packs masters, derives phone/desktop images and exports GLBs |
| `blender/check_material_scene.py` | validates preserved geometry and protected shader branches, planned inputs, UV transforms and packed maps |
| `build/material_uv_adapter.js` | local r128 QA-only per-map UV support and safe texture sharing; production renderer remains separate |
| `build/verify_materials.mjs` | checks actual exported factors/UV/maps, layouts, image costs and source-matched material views |
| `build/refine_scene.py` | constructs or re-exports the registered albedo/daylight source, then validates both delivery tiers and doors before optional guarded promotion |
| `blender/refined_maps.py` | deterministic registered albedo microdetail and equivalent Blender/web daylight environments |
| `blender/refine_scene.py` | packs 2K albedo masters, calibrates existing lights/World, embeds the recipe and exports independent delivery copies |
| `blender/check_refined_scene.py` | reopens and checks unchanged source content, protected shader branches, registered pixel limits and exact lighting recipe |
| `build/refined_lighting.js` | local QA daylight, one shadow key, environment reflections and optional half-resolution contact shading |
| `build/verify_refinement.mjs` | verifies actual delivery content, all layouts, material/lighting contracts, image costs and matched views |
| `blender/render_refined_proof.py` | renders an unsaved native Cycles proof with a temporary source-matched camera, without editing the source |
| `build/detail_scene.py` | candidate build/re-export, reopened checks, exact storage optimization, hash-bound promotion after browser proof |
| `blender/detail_scene.py`, `detail_maps.py` | natural leaf/bark/lawn masters and source-registered oak/block/deck relief; original scene retained |
| `blender/check_detail_scene.py` | validates immutable predecessor and exact allowlisted material/extra-UV changes, without saving |
| `build/optimize_detail_delivery.mjs` | deduplicates identical GLB buffer payloads; decoded attributes and all non-storage metadata remain exact |
| `build/verify_detail_viewer.mjs` | all layouts, geometry, doors, native UV1/materials, texture estimates and matched original/detail captures |
| `build/botanical_scene.py` | botanical candidate build/re-export, reopened and exported-geometry checks, exact storage optimization, separate hash-guarded promotion after browser proof |
| `blender/botanical_scene.py`, `botanical_maps.py` | replace only the 86 declared foliage meshes and extend their 10 existing trunk/stem meshes; retain predecessor meshes and pack the opaque shared leaf/bark atlas |
| `blender/check_botanical_scene.py` | validate declared botanical topology/envelopes and unchanged protected scene data through a reversible predecessor projection |
| `build/check_botanical_geometry.mjs` | compare exported protected geometry exactly and validate the 96 declared botanical source IDs |
| `build/verify_botanical_viewer.mjs` | candidate-bound production-loader checks, all layouts, unchanged/declared geometry, doors, atlas materials, texture estimates and matched tree/plant views |
| `build/prepare_web_assets.mjs --stage botanical` | stage the exact validated optimized phone asset/HDR and declared botanical metadata for the production viewer |

Run instructions and overwrite behavior are in the root `README.md`. Validation reports and screenshots are generated under `build/`; the packed organized `.blend` is a tracked source asset (Git LFS). Source IDs remain immutable while authoring names become semantic. The proof viewer explicitly restores original lighting and unsupported render properties; it does not represent final web delivery or native Blender lighting.

Planned scripts are listed per phase in `docs/roadmap.md`.

The botanical stage is verified, promoted and published as Sites version 4.
From the repository root, `npm run export:botanical` re-exports production.
`npm run botanical -- --input build/detail/house-detail.blend` reconstructs a
separate candidate from the verified preceding stage. The explicit
`--verify-existing --input build/botanical/house-botanical.blend` workflow checks
and optimizes already exported candidate-bound assets. `npm run web:assets`
selects the botanical stage, and `npm run web:build` uses that same selection.
The historical surface-detail viewer can be staged with the explicit
`node scripts/build/prepare_web_assets.mjs --stage detail` command.

After the bounded botanical browser report passes and its images are reviewed,
`npm run botanical:promote` requires the same candidate/asset hashes and an
unchanged predecessor production file before replacement. It saves a hashed
backup and a promotion receipt under `build/botanical/`. No build or export-only
command publishes the Site. See the root README for the complete server and
verification sequence.
