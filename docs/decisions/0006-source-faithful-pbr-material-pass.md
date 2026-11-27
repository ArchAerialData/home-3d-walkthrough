# 0006: Source-faithful PBR materials and separate delivery textures

Status: accepted. Date: 2026-11-24.

## Scope

Improve surface response without changing the original scene inventory, geometry,
layouts, UVs, material assignments, colors, decorative patterns or finish families.
This is the first material pass; photorealistic lighting and finer object geometry
remain separate stages.

## Decisions

1. Preserve original albedo images and all Base Color, Alpha, Emission, IOR,
   specular, coat and transmission shader branches in the authoring source.
   Permit only declared Normal/Roughness/Metallic input changes; metallic factors
   themselves retain the original values. Keep every original image packed.
2. Audit all 271 source materials, including label metadata. Upgrade 131 materials
   used by 1,090 existing meshes. Keep artwork, printed paper/books, foliage,
   fruit, glass, mirrors, emission and screen materials intact. Classification
   comes from source builder/material provenance, not arbitrary new finishes.
3. Use eight shared procedural detail families: wood grain, woven fibers, boucle,
   plaster, mineral, glazed ceramic, polished stone and fine metal brushing.
   These generate periodic tangent-normal and ORM data, not replacement art,
   plank layouts, grout lines, damage, dirt or geometry. No external assets are
   used; provenance lives beside the generated master files. Nine map profiles
   cover these eight families: wood has separate vertical and horizontal grain
   orientations for furniture versus floors/deck.
4. Store 2048px normal and ORM masters in Blender. ORM R is 1 (no baked AO), G
   modulates roughness, and B is 1 multiplied by the original metalness factor.
   Use Non-Color for both maps. No shader displacement, modifiers or topology
   changes. Conservative roughness factors reflect existing finishes; all old
   and new values are recorded in the plan.
5. Preserve original UV0 and albedo mapping. Derive additional microdetail scales
   from the source texture reference. Bake horizontal wood orientation into its
   height field before calculating normals, preserving the oak/deck grain
   direction without a rotated texture transform. A strict export check caught
   a rotation-conversion discrepancy in the pinned exporter; baking this
   orientation avoids patching the exporter or weakening the UV checks.
   Compose the source and detail transforms into one
   Blender Mapping node: the stock exporter does not traverse chained Mapping
   nodes. Validate mapping values and four independent UV probes numerically.
   This is not yet a uniform world-space texel-density implementation on every
   differently sized source box.
6. Keep masters separate from delivery. Produce filtered 256px mobile and 1024px
   desktop normal/ORM maps; retain basecolor at its original dimensions up to
   512px and encode only pixel-proven opaque delivery copies as JPEG. Preserve
   PNG for any partial alpha, including the existing oak-floor image even though
   its material is opaque. Master albedo remains exact.
   Keep generated data maps lossless PNG for this stage. KTX2 and per-style asset
   splitting remain required production optimization work. The initial 512px
   mobile experiment was over 19 MB for all layouts; reduce the delivery maps
   and omit bulky provenance JSON already retained in the Blender source. Keep
   every source ID, semantic name and runtime style/helper/door property. The
   material plan retains a 512px upper bound and records smaller-tier estimates;
   `delivery-report.json` states the actual output dimensions and byte counts.
7. Share each profile's image/sampler GPU storage. Per-material texture transforms
   must remain independent: sharing images must never collapse the normal or
   roughness scale/orientation. Measure the actual exported image count and the
   browser texture-instance inventory rather than assuming image reuse alone
   implies memory reuse.

## Comparison renderer compatibility

The original uses three.js r128. Its standard shader shares one transformed UV
between basecolor, normal and roughness maps; it cannot directly validate the new
independent mappings. The local material proof therefore uses an explicit r128
compatibility adapter only on upgraded materials. It supplies independent normal
and ORM UV uniforms, including the normal-map derivative basis, using the actual
exported [KHR_texture_transform matrix](https://github.com/KhronosGroup/glTF/tree/main/extensions/2.0/Khronos/KHR_texture_transform).

The adapter preserves original basecolor UVs, loader normal strength/orientation,
and source lighting. It rejects tangent-bearing meshes and unsupported clearcoat
cases, and tests rotated/non-uniform UV transforms and per-material texture
sharing. Export tangents are disabled for this derivative-tangent pass. The
baseline proof remains untouched. A production viewer should use a current,
separately pinned renderer with native per-map UV support, not inherit this local
compatibility adapter without review.

## Verification and phone constraints

- Verify the reopened Blender source against the unchanged geometry/UV/material
  slot fingerprints and all source IDs, bounds, topology, style/helper states,
  door rigs, and original packed image hashes.
- Hash protected shader branches before/after and after reopening. Verify only
  the 131 planned material IDs change, and each generated image is packed with
  the recorded hash, dimensions and color space.
- Check actual GLB factors, map bindings and UV matrices against the plan, and
  compare all source layout views plus closeups in both delivery tiers. Material
  pixel differences are intended; missing/moved geometry is not.
- Use a provisional ceiling of 128 MiB for the mobile tier's imported texture
  storage estimate, including mipmaps. This excludes geometry, render targets,
  shadows, decode buffers, browser overhead and the duplicated reference scene
  in the QA page. Report draw calls and triangles too.
- The existing 15 MB cold-transfer target still applies to the later complete
  public viewer. A GLB alone is not that full delivery budget. No desktop or
  software-rendered check substitutes for real iPhone/Android performance tests.

## Reproduction and safety

`python scripts/build/upgrade_materials.py` builds a candidate from the current
organized source, exports tiers, and runs checks. `--update-source` replaces the
generated production source only after verification, retaining its predecessor
under `build/materials/`. It refuses to reapply over an already upgraded file.
`--export-only` exports the supplied upgraded source without saving over it.
It reconstructs material reports from embedded metadata; cached image inputs
are checked against their packed-byte hashes. Source replacement also verifies
that production has not changed during the export/review, preserving concurrent
authoring saves. The explicit `scene:prepare` npm command avoids triggering the
Blender pipeline as an npm installation lifecycle hook.
Reconstruct the prior organized candidate first when reproducing from original
HTML; do not reconstruct over later manual authoring work.
