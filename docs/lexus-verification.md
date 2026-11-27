# Caillou RX350 approximation and last patio cleanup

Revision 2 (Sites version 13) supersedes the initial vehicle geometry and side
labels below. See `docs/shed-car-revision-verification.md` and decision 0021:
32 meshes, 23,172 triangles, 511,048-byte delivery, corrected US-left steering,
actual wheel cutouts and verified painted-door/body/wheel clearances.

Decision 0018 records user approval and manufacturer reference. Reproduce with
`npm run caillou:lexus`, then `npm run web:build`. The separate editable source
is `source/blender/caillou-lexus.blend`; the original house and prior supplements
are hash-protected by the build wrapper. Car geometry is project-authored,
without downloaded mesh/texture assets. Lexus branding identifies the requested
approximation and does not imply manufacturer authorship or endorsement.

Native saved/reopened checks pass: four independent linear hinge actions at
0/15/30, all geometry inside the original driveway, 28 meshes and 10,340 triangles.
Native/export identities are in `build/lexus/report.json`. The optimized asset
is 229,476 bytes and uses eight constant PBR materials, no texture allocations.
Actual GLTFLoader parsing and viewer binding pass without a renderer. Each door
opens outward 62 degrees while every unrelated mesh remains unchanged. Car doors
start/reset closed; original house doors retain their existing default pose.
All car meshes and collision footprints are restricted to Caillou. Four dynamic
leaf collision segments supplement the body footprint.

The final patio removal leaves 41 authored groups, 115 delivery meshes, 64,600
triangles and 35 patio colliders; the car adds one separate body collider.
`build/patio/removal-verification.json` confirms 460 retained attribute/index
accessors and material records are exact against the prior full patio.

40 renderer-free web tests, 321 Python tests and the static production build
pass. No browser, GPU renderer, stress suite or physical phone was used.
Visual appearance and on-device interaction remain unqualified under the user's
low-load constraint. Native dimensions and lightweight shape are approximations.

Published as Sites version 11 at `2026-11-26T23:50:24.301064+00:00`, source
commit `9e079b6baec164a79c2c662a80f56ff260b97d0d`. Receipt:
`build/sites/lexus-patio-publication-receipt.json`. Fresh anonymous sequential
HTTP verification passes 21 checks with exact asset/bundle hashes, covering
22,167,600 bytes. Report: `build/verify/patio-hosted-delivery.json` (combined
patio/car release). This measures delivered files, not rendering or performance.
