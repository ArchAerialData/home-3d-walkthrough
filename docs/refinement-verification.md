# Registered albedo and daylight refinement

This is the second material pass, authorized on 2026-11-24. It changes existing
surface images and lighting, with the original HTML as the content authority.
See [decision 0007](decisions/0007-registered-albedo-and-daylight.md).

## Scope

- 52 registered 2K color masters on 88 existing materials / 456 meshes: wood,
  fabric, rugs, mineral surfaces and stone. Artwork, books, displays, foliage and
  untextured finishes are excluded.
- Original image registration, palette, large patterns, edges and transparency
  are protected. New neutral detail is bounded to five sRGB code values and has
  zero local mean before 8-bit quantization. Original packed images are retained.
- The previous 18 shared 2K normal/ORM masters, all shader factors, UVs and
  material assignments remain protected by the first-pass checks.
- Existing lights receive explicit calibrated strengths. Only the existing
  sun's rotation changes, to aim at the original HTML target. Its position and
  scale remain fixed. All other light and object transforms remain fixed.
- A packed analytic daylight World and an equivalent web HDR add environment
  lighting. The web proof uses one shadow key, optional half-resolution contact
  shading, and FXAA. These add no model content or baked object shadows.

## Checks and artifacts

The native Cycles proof exposed an earlier collection-visibility defect: excluded
style parents still had explicitly enabled room children, allowing furnishings
from multiple styles into one render. The organization and refinement scripts now
propagate inherited style masks to every descendant. Validation checks actual
per-style source-mesh membership as well as flags. This corrects visibility only;
no geometry, placement, source inventory or material is changed by the repair.
Earlier browser proofs selected variants independently and were unaffected.

The final environment gate also caught Blender 5.3's generated-image `save()`
conversion to an sRGB-encoded floating EXR. The generator now uses `save_render()`
with explicit 32-bit Linear Rec.709 output in a temporary scene, reloads/packs the
EXR, and compares every decoded channel with the analytic recipe (zero measured
error). The saved checker independently samples the linear sky and rejects a
gamma-encoded image mislabeled as linear. The web HDR remained byte-identical.

`scripts/blender/check_refined_scene.py` independently checks the saved candidate,
including per-pixel albedo limits, original image provenance, complete protected
state, all three view layers, helpers, doors and calibrated lighting. It projects
only declared image references back to their retained originals in memory to run
the complete first-pass checker, then restores them without saving.

`scripts/build/verify_refinement.mjs` checks actual GLB geometry, material factors,
normal strength, UV transforms, embedded image dimensions, alpha, compiled shaders,
lighting positions, contact-shading effect, restoration of original lighting and
browser errors. Full review covers 66 phone and 27 desktop matched views. The door
checker separately exercises all nine exported clips on the refined phone asset.

The recipe and protected-state records are packed into `scene.refinement.json` in
the Blender file. Reproduction commands are in the root README. Generated evidence
lives under `build/verify/` and `build/refinement/`; it is not committed.

## Browser and native results

- The reopened source passes with zero errors: all 1,985 original nodes, 1,786
  meshes, 114,533 triangles, 97 captured original image hashes, UVs, material slots,
  helpers and nine door clips remain verified. All 52 refined masters / 88 bindings
  pass; maximum RGB delta is 5.5 code values after quantization, maximum local
  block-mean delta is 0.2421875, and alpha is exact. Independent linear environment
  sample error is 4.74e-8.
- All 93 matched views pass: 66 phone and 27 desktop, across all three layouts.
  Every one of the 131 upgraded materials compiled in each tier, with zero browser
  or shader errors. All 122 map-alpha checks per tier pass.
- Actual exports retain all 1,786 source meshes and 114,533 triangles. Maximum
  bounds conversion error is 0.000010546 m, below the 0.0001 m tolerance. Protected
  PBR factors, normal strength and UV transforms pass. All 88 albedo bindings match
  their exact delivery images; normal/ORM bindings match bytes or independently
  decoded lossless RGBA when Blender reencodes PNGs.
- All nine exported phone door clips pass endpoint, independent playback and
  UI close/open/reset checks. Hidden helpers and style-specific collisions pass.
- All thirteen web light positions remain fixed; only the original sun casts
  shadows. Contact shading has a measured image effect, and restoring source
  lighting produces zero pixel difference in both delivery tiers.
- The corrected native source has exactly 882 / 914 / 852 included, visible and
  renderable source meshes in its three respective walk-mode layers. The native
  Oxblood proof uses those saved settings without visibility overrides, with roof
  enabled. Cycles 32-sample denoising on the RTX 4070 Ti SUPER produces
  `build/verify/refined-native-living.png`; all source/file restoration guards pass.
- 193 Python tests and eight Node tests pass. Blender probes also cover corrupted
  image-cache rejection, alpha encoding boundaries, light rotation modes,
  environment directions and the mixed-style visibility regression.

| Delivery artifact | Encoded bytes | Estimated imported RGBA8 textures with mipmaps |
|---|---:|---:|
| Phone GLB | 14,667,108 | 99.75 MiB |
| Desktop GLB | 33,189,864 | 312.75 MiB |
| Shared web environment HDR | 222,185 | 2.25 MiB prefiltered environment |

Model plus HDR transfers are 14,889,293 bytes for phones and 33,412,049 bytes for
desktop. These exclude application code and other site resources. Phone imported
textures stay below the stage's 128 MiB ceiling; this is not a total GPU budget.
The proof additionally allocates 16 MiB / 64 MiB shadow textures by tier and about
4.86 MiB of color/depth/contact targets at its paired viewport size. Allocations
scale with viewport resolution. Driver, decoding and geometry costs are additional.

Main-pass draw calls remain high: 832 / 864 / 802 in the three dollhouse layouts,
and a peak of 914 calls / 46,589 triangles across captured views. Contact shading
adds two fullscreen calls; shadow-map draws are separate from these counts.

Artifact hashes:

- Refined Blender candidate: `ddc9c51e9a7547e4574fd115eafd0dee9faf8ce3eeca7256d79275649eb297b2`.
- Phone GLB: `890cca4878daf2b6547e59e7673e3354d738a2283a424893f99b858c057f9f4a`.
- Desktop GLB: `17bd462a9a6e78ca2545ac5e8fd92dda89b661c912300cd26fe522c2b90d6521`.
- Original HTML remains `5a3f10c6d12821d60ce81d42cd3200b6ea9877d0015f65e96639126c1426493a`.

The verified 195,364,799-byte candidate was promoted to
`source/blender/house.blend` with identical bytes. The previous first-pass source
is preserved at `build/refinement/previous-house.blend` (SHA-256
`750c6d7e55e42101b8f5ecfaaaa96c2b96ff00cfae951871474f3eb292d7f1e1`).
Promotion checked the native and saved-source reports, both actual GLB hashes,
the lighting/HDR hashes, door results and unchanged production source before an
atomic replacement. Receipt: `build/refinement/promotion-receipt.json`.

## Limits

This is a restrained surface and lighting refinement, not the final photorealistic
release. No finer mesh details have been added. The QA viewer still loads all three
layouts and retains the original many-object draw-call cost. Asset sizes and
estimated texture allocations are not a real-phone performance measurement.
Production asset splitting, compression, batching that preserves identity and
interactions, adaptive effects, actual iPhone/Android tests and public Sites hosting
remain required. The native Cycles proof and web renderer use different shading
and light units; their images are not expected to be pixel-identical.
