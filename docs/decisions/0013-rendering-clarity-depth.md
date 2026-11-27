# 0013 — Rendering clarity and coplanar opening surfaces

Status: accepted; implementation and release verification in progress.
Date: 2026-11-24 (user's local date).

## Request and preserved scene

The user requested clearer rendering and more readable bottle labels on phones
and desktops, and identified clipping around an opening. This changes delivery
quality and the treatment of verified coplanar surfaces. It does not authorize
new geometry, objects, placements, dimensions, patterns or staging changes.

Retain the accepted version-7 scene: botanical house, oversized TV, 15 declared
furniture translations, hidden Caillou ottoman/cup and five bottle placements.
Preserve all original layouts, geometry, UVs, transforms, material factors,
collision lists and door clips. The base house GLB and production house source
remain immutable. Higher texture delivery must derive from the verified Blender
export and preserve each existing image's registration and material binding.

## Resolution and filtering

`web/src/render-quality.js` defines a stable viewport/DPR policy, recalculated on
resize rather than oscillating with frame timing:

- Phones: target the device DPR up to 2, bounded by 1,600,000 drawing-buffer pixels.
- Desktops: target at least 1.25 and at most 2.5 DPR, bounded by 5,000,000 pixels.
- Both: respect the GPU texture-dimension limit. The pixel budget is a hard cap;
  very large viewports may consequently render below one device-independent pixel.
- Texture anisotropy is capped at 8 and the device's supported maximum.

At 390 × 844 and native DPR 2 or 3, the drawing buffer is 780 × 1,688: 1,316,640
pixels, 77.8% more than the previous 1.5-DPR ceiling. A 1-DPR 1280 × 720 desktop
uses 1600 × 900, 56.25% more pixels. These are allocation calculations, not FPS
measurements. The current HDR/depth/half-resolution-AO targets cost approximately
13 bytes per rendered pixel; textures, shadows, the display framebuffer and
driver allocations are additional.

The composite pass skips FXAA in low-contrast regions and retains 20% of the
original sample when filtering an edge. Edge decisions use a compressed
perceptual-luminance estimate; scene color remains linear until the existing
ACES/sRGB output. Do not add an unbounded sharpening effect, another scene pass
or visible quality controls for this change.

## Texture delivery

Use a hash-verified sidecar for eight selected higher-resolution color families
already present in the verified desktop export. Preserve native image content,
UV transforms, color space and assignments; do not enlarge low-resolution images
and describe that as new detail. The existing phone GLB remains unchanged.

Deliver the bottle's existing 408 × 822 label losslessly as PNG from its saved
Blender source. Its geometry, UVs, physical dimensions, materials and placements
stay unchanged. The source image and provenance remain recorded next to it.

Final sidecar membership, bytes, texture-memory estimates, image hashes and
bottle artifact identities must come from the new validation reports. Early
cost estimates are not release evidence.

The staging report now verifies eight color families /40 material bindings,
1,083,446 additional image-body bytes and 24 MiB of additional RGBA+mip storage
after old unreferenced allocations are disposed. The lossless label overlay is
350,668 bytes, 222,992 bytes larger than version 7. These scoped asset estimates
are not total public transfer or device-performance measurements.

## Opening depth conflict

Treat the observed reveal/trim clipping as a depth-order problem only where
numerical inspection establishes exact coplanarity. A scoped render-material
depth bias may resolve those specific overlapping faces without displacing
vertices or moving objects. Keep the override inventory and original material
properties independently auditable. Do not apply a global offset or loosen the
geometry tolerance to conceal intersections.

The numerical report identifies 54 original trim meshes using
`mat.source.000038`, against ten opening-wall meshes. The exact list is in
`web/src/render-depth-plan.json`; one shared runtime material clone applies
`polygonOffsetFactor=-1` and `polygonOffsetUnits=-2`. Original material properties
and textures remain available for exact restoration. Matched browser acceptance
is still required before release.

## Acceptance

- Prove the base and accepted presentation geometry/transforms remain unchanged.
- Check sidecar provenance, decoded image dimensions, binding and memory costs.
- Verify the actual drawing-buffer dimensions and rendering limits on a desktop
  and touch-enabled phone viewport, including native DPR 2/3 cases.
- Review matched bottle/surface and opening views in the in-app browser.
- Recheck controls and original-layout restoration after integration.
- Publish to the existing public Site and verify exact anonymous served assets.

Record final evidence in [clarity verification](../clarity-verification.md).
Physical iPhone/Android performance remains unqualified until tested on devices.
