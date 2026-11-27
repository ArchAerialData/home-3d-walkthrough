# First PBR material pass — 2026-11-24

Later correction: a native Cycles proof exposed a pre-existing Blender collection
visibility issue that the initial flag checks missed. The refinement stage fixes
inherited style exclusions and validates actual view-layer mesh membership. The
browser material/geometry evidence below is unaffected. See
[refinement verification](refinement-verification.md).

The first pass improves surface normals and roughness on 131 materials used by
1,090 original meshes. It preserves the original scene and all three layouts.
This is a material foundation, not the finished photorealistic presentation:
the original albedo patterns and lighting still dominate the appearance, and
some changes are subtle at ordinary viewing distance.

The verified candidate is now `source/blender/house.blend` (75,277,034 bytes),
SHA-256 `750c6d7e55e42101b8f5ecfaaaa96c2b96ff00cfae951871474f3eb292d7f1e1`.
Its previous organized version is retained at
`build/materials/previous-house.blend`. The production copy is byte-identical to
the reopened, validated candidate; all delivery checks passed before replacement.

## Authoring source

- Blender 5.3.0; packed 2048px normal and ORM masters in nine profiles covering
  eight surface families: wood, woven fabric, boucle, plaster, mineral, ceramic,
  polished stone and brushed metal. Wood has a separate horizontal grain profile
  for the existing oak floor and deck.
- All 1,985 original nodes, 1,786 meshes and 114,533 triangles remain. Geometry,
  UVs, source IDs, material assignments, transforms and all three layouts are
  unchanged. Maximum source bounds error remains approximately 0.0102 mm against
  the existing 0.1 mm coordinate-conversion tolerance.
- All 97 original images remain packed with their original hashes. Protected
  Base Color, Alpha, Emission, IOR, specular, coat and transmission shader
  branches match the organized baseline. Original metallic factors are retained.
- Exactly 131 declared materials change; the other 140 source records, including
  15 label records, are preserved. No displacement, geometry detail, new objects,
  new decorative patterns or lighting changes are included in this pass.
- All 15 room proxies, 62 collision proxies, source style masks, cameras/spawn
  and nine door rigs remain intact. The source-open door pose is the default.

The reopened-file proof is `build/verify/material-saved-report.json`. It checks
the saved candidate, every generated map's packed/file hash, the declared shader
inputs and independent UV probes against the embedded plan. The original HTML
SHA-256 remains
`5a3f10c6d12821d60ce81d42cd3200b6ea9877d0015f65e96639126c1426493a`.

## Delivery and visual verification

Phone detail maps are filtered to 256px; desktop detail maps are 1024px. Original
albedo dimensions are retained up to 512px. Opaque color delivery copies use
JPEG; normal/ORM maps and any image with partial transparency use PNG. The
authoring images remain unchanged. The original oak image has partial pixel
alpha even though its material is opaque; its delivery copy retains that alpha.

| Tier | Detail resolution | Whole-scene GLB, all three layouts | Imported texture estimate, RGBA8 + mipmaps |
|---|---:|---:|---:|
| Phone | 256px | 13,955,672 bytes (13.96 MB) | 81.25 MiB |
| Desktop | 1024px | 31,071,572 bytes (31.07 MB) | 176.25 MiB |

Phone delivery meets the provisional 128 MiB asset texture-estimate ceiling.
Sharing reduces 393 per-material detail texture instances to 19 shared instances
without merging their UV transforms. These are uncompressed-texture estimates,
not physical-device memory measurements or total application memory.

| Layout | Dollhouse main-pass draw calls | Dollhouse triangles | Peak active phone texture estimate across reviewed cameras |
|---|---:|---:|---:|
| Oxblood & Olive | 832 | 42,543 | 43.67 MiB |
| Teal & Rust | 864 | 43,093 | 43.33 MiB |
| Sage & Sand | 802 | 39,299 | 42.42 MiB |

The highest reviewed main-pass count is 914 draw calls. Shadow passes are not
included. These unchanged-source counts remain an optimization issue for the
future phone viewer; no frame-rate claim is made.

The QA viewer compares source lighting and matched cameras using the actual
exported materials. Its explicit r128 adapter supplies independent detail UVs
and shared image storage while preserving original basecolor mapping. The
baseline proof still uses its original path. This adapter is for local
verification; the production viewer needs a separately pinned modern renderer.

The full run covers 66 phone views (19 original cameras plus three material
closeups, across all three layouts) and 27 desktop views (six representative
cameras plus three closeups per layout). Material pixel changes are intentional;
source inventory, bounds, material-factor/UV contracts, alpha preservation and
helper states are strict checks. Nine door clips are checked closed, halfway and
source-open, including playback isolation and UI close/open/reset.
The exported geometry's maximum bounds error is 0.01055 mm, below the existing
0.1 mm tolerance. The maximum exported detail UV probe error is 1.526e-6 against
a 1e-5 tolerance; all 131 upgraded shaders compile in each tier.
All 93 comparisons, all 122 material-map alpha checks per tier, and all nine
door interactions pass. There are zero browser or shader errors. Maximum door
endpoint error is 9.285e-7 m. The two oak materials retain the original image's
958 partially transparent pixels with zero alpha error in canonical orientation.

The verified GLB hashes are:

- Phone: `8b3b1188272bad3803ccfe92a296b338af496fc2b1fc8be378d5c67cd1f96400`.
- Desktop: `c253b5993e1231b458f69a41bc58490e76c3d49af268c1afd10326e31af28303`.

The live original's three layouts and the local side-by-side material views were
also inspected in the in-app browser. As before, the live original's unseeded
procedural realization can vary; numerical comparisons use the fixed seeded
build copy of the untouched HTML.

## Evidence and reproduction

- `build/materials/upgrade-plan.json` and `upgrade-report.json`: source decisions,
  coverage, protected shader hashes and master-map provenance (also embedded in
  the `.blend`).
- `build/materials/delivery-report.json`: actual derived dimensions, encoded
  bytes, hashes and omitted delivery-only provenance fields.
- `build/verify/material-review.json`: actual GLB contracts, alpha preservation,
  all matched views, image/texture costs, draw calls and browser errors.
- `build/verify/material-interaction-mobile.json`: checks against the actual
  mobile GLB hash and its nine animation clips.
- `build/verify/material-opacity-audit.json`: original packed-image opacity audit
  and transparent/opaque/data-map conversion sentinel checks.

The automated suite passes 146 Python tests and five Node tests. Twelve Blender
sentinel checks also pass for opaque/transparent/data-image conversion, untouched
source pixels and recovery from a corrupt image cache. Binary masters and the
`.blend` are covered by the repository's Git LFS rules.

The alpha check compares exact pixels after accounting for the source texture's
declared upload orientation versus glTF. Its regression test rejects flattened
alpha and relocated pixels; a matching alpha histogram alone is insufficient.

Use `npm run export:materials` to regenerate delivery and verify the current
production source without resaving its masters. On a fresh checkout, first
regenerate extraction/comparison assets as described in `README.md`. Full
reconstruction starts from `build/organize/house-organized.blend`; do not rebuild
over later manual authoring work. See decision
[0006](decisions/0006-source-faithful-pbr-material-pass.md).

## Remaining work

Texture-memory figures are conservative RGBA8 plus mipmap estimates for the
imported asset; they exclude the duplicated reference scene, geometry, render
targets, shadow maps, decode buffers and browser overhead. They are not measured
device VRAM or a phone frame-rate result. The 15 MB target covers the entire
first-playable website, so a GLB below that size does not by itself meet it.

Further material refinement, faithful higher-resolution albedo work, object
construction detail and lighting remain. Production work includes KTX2, shared
house/per-style loading, draw-call reduction without deleting content, touch
controls and public ChatGPT Sites delivery. Real iPhone Safari and Android
Chrome tests remain required before release.
