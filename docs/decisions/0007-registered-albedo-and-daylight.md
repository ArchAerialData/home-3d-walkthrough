# 0007: Registered albedo refinement and portable daylight

Status: accepted. Date: 2026-11-24.

The user authorized continuing texture and lighting refinement after the first
PBR pass. Preserve every source mesh, placement, layout, UV, material assignment,
helper and door rig. This stage changes no geometry and adds no scene objects.

## Albedo changes

Decision 0006 remains the first-pass baseline. This separate stage permits only
declared Base Color image substitutions on 88 evidenced natural-surface materials
covering 456 existing meshes and 52 distinct source images. All other shader
branches, factors and mappings remain governed by the previous strict checks.
Artwork, books, screens, foliage and finishes without an existing color map are
excluded. All captured and actually bound original images remain packed.

Generate 2K masters by registered bilinear interpolation of the actual bound
image, with restrained neutral fine-detail additions. Keep the original grain
direction, palette, seams, grout, decorative patterns and alpha. New detail is
bounded to five sRGB code values, identical across RGB channels, with zero mean
in registered blocks of 8x8 source pixels. Protect existing strong edges and
colors near clipping. No damage, dirt, seams, veins, motifs or baked lighting are
added. The deterministic plan and independent pixel checks specify exact
sampling coordinates and quantization tolerances. No alignment search is used.

The prior source-canvas-to-imported-image conversion can differ by at most one
RGB code value because of alpha premultiplication; require declared identity or
vertical-flip orientation and exact alpha. Refinement checks compare against the
actual bound original, independently of that conversion allowance.

Phone albedo retains native image dimensions, except 256px wood maps may use
512px and 128px fabric maps may use 256px. Desktop wood/stone uses 1024px, other
refined surfaces 512px. Derive these from the same masters, without reseeding or
rephasing. Keep normal/ORM delivery at the first-pass 256px/1024px tiers. Measure
actual loaded texture instances, not just unique source files.

## Lighting

Persist the recipe in `config/refined-lighting.json` and embed it in the Blender
source. Use a project-authored analytic daylight environment, without background
artwork or an additional hard sun disk. It adds no scene content or third-party
assets. The existing source sun remains the single web shadow key; all thirteen
source light positions remain fixed. Adjust their strengths and ambient balance
using explicit, recorded parameters. Enable shadow casting on existing opaque
architecture in addition to the source caster set; exclude transparent glass.

The imported native Blender sun had no source-target orientation and the lights
retained placeholder photometric conversion values. Correct only that existing
sun's rotation to the original target, retaining its translation and scale.
Calibrate native Blender light energy separately from the old viewer's normalized
intensities. Keep all other object transforms exact. Add a packed World environment
and AgX authoring display; the local source-compatible viewer retains ACES.
These recipes are reproducible, not a promise of pixel-identical renderers.

Web and Blender environments encode the same analytic directional function in
their respective coordinate frames. Blender's lookup is verified against the
[Cycles equirectangular projection implementation](https://github.com/blender/blender/blob/main/intern/cycles/kernel/camera/projection.h),
with the environment node using that mapping in
[Cycles image sampling](https://github.com/blender/blender/blob/main/intern/cycles/kernel/svm/image.h).

For the web proof, prefilter the environment once with PMREM and use half-resolution
contact shading derived from the color pass's existing depth texture. Eight depth
samples plus a depth-aware composite/FXAA require no second geometry pass. This
effect is view-dependent contact shading, not baked global illumination. Its
lighting/AO controls must restore the original source-lighting mode without drift.

## Validation and delivery

The refined-source checker validates each replacement, then temporarily rebinds
only declared original image references in memory to execute the complete earlier
scene/PBR contract. Restore actual references in `finally`; never save the projected
state. Compare fixed object/material graphs and expected light/World/render state.
Reopen the saved candidate before delivery approval. Record matched views, alpha,
door behavior, browser/shader errors, and environment/shadow/render-target memory
separately from imported texture storage.

The native render also uncovered a pre-existing authoring visibility defect:
parent-only style exclusions left child collections enabled. Propagate inherited
style masks through every descendant and validate actual per-style mesh membership.
This is a visibility correction, with geometry, object inventory and materials
unchanged. Native proof rendering must reject mixed variants rather than hide the
defect with temporary per-object overrides.

The production file is replaced only after checks, with an unchanged-source hash
guard and a backup. Full source reconstruction remains separate from re-export.
No new public website or real-phone performance claim is part of this authoring
stage. Phone texture compression, draw-call optimization, actual device tests and
public ChatGPT Sites release remain required.
