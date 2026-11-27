# Natural surface detail verification

2026-11-24. Decision [0009](decisions/0009-natural-surface-detail.md).

Local acceptance and browser verification passed. The verified candidate was
promoted to the production Blender source and published as Site version 3 at
the existing [public walkthrough](https://home-walkthrough-dg-2026.mellybih.chatgpt.site).
The anonymous hosted smoke check passed, and the published viewer was confirmed
visually in the in-app browser.

## Scope

Eight existing materials now affect 206 original meshes: 86 foliage meshes
(the tree's five canopy volumes and 81 indoor foliage volumes), 114 bark/stem
meshes, one lawn, two oak floors, two deck surfaces and one block wall.
Fifteen packed color/normal/roughness masters add leaf, bark and grass detail
plus relief aligned to existing oak grain, deck boards and masonry joints.
Grass and bark sources are native 2K; foliage is native 1K. The original scene's
colors set mean linear RGB. No holes, silhouette changes or new objects are used.

Original positions, topology, normals, UV0, material assignments, hierarchy,
style membership, roof behavior, helpers and all door clips are retained.
Exactly 200 existing vegetation meshes receive an extra `detail.surface` UV
layer to scale the detail without changing the original UV layer.

## Artifact identities

- Original HTML SHA256: `5a3f10c6d12821d60ce81d42cd3200b6ea9877d0015f65e96639126c1426493a`.
- Predecessor production SHA256: `ddc9c51e9a7547e4574fd115eafd0dee9faf8ce3eeca7256d79275649eb297b2`.
- Detailed production/candidate SHA256: `4fb2c4cf65f62db9c126fbaa763ecddc9a1f162f432d4bf7a7e56c49e3b2df11`.
- Production size: 257,942,259 bytes, saved by Blender 5.3.0.
- Optimized phone SHA256: `edbe483d2c1c47d0258ed64cc89acf041b57cf50de28de838b601c992cd9c8d2`.
- Optimized desktop SHA256: `0c222e5a3c715ffdb8437aa83c8dc7c9822a168a511922e5a67478403b9319d4`.

`build/detail/build-report.json` records the accepted local run at
2026-11-25 01:48:19 UTC (2026-11-24 locally), including each evidence file's hash.

## Independent fidelity evidence

`build/verify/detail-geometry-report.json` compares both tiers against the
hash-anchored prior export. All 2,087 exported nodes and 1,786 source meshes are
retained. All 5,512 original attribute arrays and 1,863 index arrays are decoded
bit-identical; source triangle count remains 114,533. All nine animation clips
and their tracks are exact. The 200 new UV1 arrays match the declared mapping
(including glTF's V conversion) within 8.345e-7; original geometry error is zero.

`build/verify/detail-palette-report.json` independently decodes the packed color
masters and checks opaque alpha and mean reflected linear RGB. Maximum channel
mean errors: grass 0.000304, bark 0.000181, foliage 0.000020, each below 0.002.
All natural color alpha values remain 255.

The saved checker compares the detailed state, validates only the planned
material/UV additions, projects those changes back in memory, then runs the
unchanged predecessor checks. All 52 earlier registered-albedo tests and the
predecessor geometry/material/helper/door contract passed. An initial checker
restoration bug recreated nodes alphabetically; preserving insertion order fixes
that verifier-only mismatch without changing the candidate or any tolerance.
The corrected read-only projection probe restored the complete state exactly.
The final saved check then repeated candidate-state, declared-transition,
palette, UV mapping, predecessor-projection and restoration checks, with zero
errors or restoration differences. It reused the already-passed predecessor
contract from the same candidate bytes through the explicit
`--reuse-predecessor-report` guard. The preserved evidence is
`build/verify/detail-saved-report-before-order-fix.json`; its sole failure was
the now-corrected restoration issue. Both reports are hash-bound in the receipt.

The pipeline records candidate, report, map, raw-export and optimized-export
hashes. Promotion requires passing saved, palette, geometry and browser proofs
for those same bytes, and an unchanged production file. The previous source is
backed up under `build/detail/previous-house.<previous-sha256>.blend` before
atomic replacement. Promotion completed at 2026-11-25 01:52:37 UTC
(2026-11-24 locally), recorded in `build/detail/promotion-receipt.json`.
`source/blender/house.blend` now has the detailed production hash above.
The retained backup is
`build/detail/previous-house.ddc9c51e9a7547e4574fd115eafd0dee9faf8ce3eeca7256d79275649eb297b2.blend`,
195,364,799 bytes with the predecessor hash unchanged.

## Delivery and browser evidence

The exact binary-storage optimization is accepted locally:

| Texture tier | Raw export bytes | Optimized bytes | Bytes removed |
|---|---:|---:|---:|
| Phone | 17,755,272 | 11,600,180 | 6,155,092 |
| Desktop | 46,370,988 | 40,217,000 | 6,153,988 |

This pass shares identical binary payload storage. Every node, mesh, accessor,
material, image and animation keeps its identity and index. All buffer-view
payloads, decoded accessor components and encoded image bytes compare exactly;
JSON differs only in buffer storage lengths and offsets. There is no
quantization, topology change, image re-encoding or index remapping. Proofs are
`build/verify/detail-mobile-optimization.json` and
`build/verify/detail-desktop-optimization.json`. The raw geometry proofs transfer
to the optimized files through these exact before/after comparisons.

The new phone download is 3,066,928 bytes (20.91%) smaller than the previous
public 14,667,108-byte model. This storage reduction does not reduce decoded
texture memory.

The phone GLB retains 113 image records. Its RGBA8 mip estimate for unique encoded
images is 90.42 MiB; this is not a live GPU measurement and excludes sampler/color
space allocation variants, environment, geometry, render targets and drivers.
The production browser audit counted 113 imported texture Source/cache-key
allocation groups, estimated at 94,808,484 bytes (90.416 MiB) with requested
mipmaps, below the provisional 128 MiB material-image ceiling. This is an
estimate rather than a GPU measurement and excludes environment, geometry,
render targets, decoded CPU images and driver overhead. No comparison with
the prior version's runtime texture allocation is claimed.

`build/verify/detail-browser-report.json` passed all 13 checks with 16 matched
original/detail screenshots and zero browser errors. It binds the promoted
Blender hash and the exact optimized phone GLB. The production loader was
tested at 960 × 720 desktop and 390 × 844 emulated-touch viewports. Coverage
includes all three styles in walk/orbit modes, source transforms and bounds,
all nine doors' endpoints/midpoints and isolation, and native material factors,
per-map UV channels, orientation, color space and alpha. All 256 materials and
526 texture bindings passed; 526 alpha checks and 402 opaque PNG pixel checks
were exact, with zero UV probe error. JPEG RGB decoder differences are excluded
from pixel-exact comparisons. Matched desktop views cover all living-room styles,
covered porch, uncovered patio and orbit; phone comparisons cover living and
orbit. These checks validate the production phone asset on both viewport sizes.

All eight matched original/detail pairs were reviewed visually in the in-app
browser. The source layouts and object placement are retained, with the new
wood, masonry and vegetation surface detail visible. This visual review
supplements the numerical preservation checks above.

## Public deployment

`build/sites/detail-publication-receipt.json` records a successful deployment
at 2026-11-25 01:54:20 UTC (2026-11-24 locally):

- Public URL: [Home — Interactive Walkthrough](https://home-walkthrough-dg-2026.mellybih.chatgpt.site).
- Site version: 3, `appgprj_6b062a1f57dc8191a9b2ec5b2210fdfd~appgver_2ddb5dba7da88191880e8226ab868f26`.
- Deployment: `appgdep_6b063fc5d18881919cb01c87559f488e`, status `succeeded`.
- Published source commit: `c669253477bfa67c76142d12af35895be1f94eb9`.

`build/verify/public-viewer-hosted.json` records the passing anonymous smoke
check from 2026-11-25 01:54:44–01:55:06 UTC. A fresh unsigned-in Chromium context
at 390 × 844 loaded the document, JavaScript bundle, model and HDR with HTTP 200.
The hosted 11,600,180-byte GLB matched the verified phone SHA256 above; the
222,185-byte HDR retained SHA256
`1791fc8951288e79d184469340b08300361de99e9843f0bbc12a844de3bd1030`.
Bundle `index-BL8bpjpy.js` was 704,602 bytes with SHA256
`7df17293a3c0d65ee21009bf4950d78d3c0318eebb4a42036e952578d25c393a`.
The loaded source inventory was 1,786 meshes / 114,533 triangles; mode/style
menus, simultaneous touch movement/look and input cancellation passed with
zero browser errors. The published living-room screenshot is
`build/verify/detail-public-living.png`. The live viewer was also confirmed
visually in the in-app browser. This was browser emulation, not a physical-phone
test.

The public viewer continues to use the phone GLB on both screen sizes. Desktop
delivery receives independent exact export checks; that does not claim the public
viewer uses the larger desktop texture tier. Real iPhone Safari/Android Chrome,
sustained FPS, mobile-network transfer and OS background/resume qualification
remain outstanding.
