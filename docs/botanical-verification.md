# Botanical geometry verification

2026-11-24. Decision [0010](decisions/0010-botanical-geometry.md).

Native validation, independent export checks and exact storage optimization
passed for the corrected leaf-color candidate below. Final browser and visual
acceptance also passed, and that exact candidate has been promoted to production.
The botanical update is published as Sites version 4. The
[public walkthrough](https://home-walkthrough-dg-2026.mellybih.chatgpt.site/)
passes fresh anonymous verification and was inspected visually in-app.
The previous surface-detail version 3 remains documented in
[detail verification](detail-verification.md).

## Authorized scope

The user explicitly requested actual branches and individual leaves in place
of the original solid foliage blobs. This permits topology changes on exactly
96 existing source mesh components while retaining plant placement, overall
envelopes, object identities/transforms and all three layouts:

| Existing content | Changed components | New leaves |
|---|---:|---:|
| One outdoor tree, five canopy components | 5 foliage + 1 trunk | 5,000 |
| Nine indoor plants, nine foliage components each | 81 foliage + 9 stems | 1,296 |
| Total | 96 | 6,296 |

Each outdoor canopy contains 1,000 shaped leaves; each indoor foliage component
contains 16 broad curved blades. Tapered twigs connect the blades within each
component, and branches appended to the ten existing trunks/stems connect the
foliage components to their plant. No new scene objects or plants are added.
Original trunk surfaces remain retained as exact geometry/UV/shading prefixes.
The other 1,690 source meshes, including pots, remain protected by the preceding
stage's exact-data contract. Object transforms, parent relationships, style
membership, lights, collision metadata, helpers and all nine door clips are
also protected.

The deterministic pure generator creates opaque leaf outlines rather than
transparent cards. Its local geometry occupies 98% of each original half-extent
and remains inside the local ellipsoid. Blender integration fits the whole
replacement to 99% of the original world AABB, including rotated indoor lobes,
without changing the source object's matrix. The acceptance gate allows at most
5% dimension shrink and no envelope expansion beyond numerical tolerance.
Connecting trunk branches must remain inside the original whole-plant envelope.
Gaps between individual leaves are intentional; exact original blob topology
and a watertight outer silhouette are no longer requirements for these objects.

## Candidate and material identities

- Original HTML SHA256: `5a3f10c6d12821d60ce81d42cd3200b6ea9877d0015f65e96639126c1426493a`.
- Predecessor production SHA256: `4fb2c4cf65f62db9c126fbaa763ecddc9a1f162f432d4bf7a7e56c49e3b2df11`.
- Production/candidate size: 269,544,945 bytes (`source/blender/house.blend` and `build/botanical/house-botanical.blend`).
- Production/candidate SHA256: `3f6f8f43280ed83db627ab1504c4d1e6f838756828565292fb80560cdaa52be1`.
- Verified source triangle count: 218,217; including exported helpers: 218,993.
- Optimized phone SHA256: `6358e2182d798f3d8f82dffbe7d15f84c0ec0f4a84a82b1261eb3edcf2daefc7`.
- Optimized desktop SHA256: `dce31aba168f347b2baec6609f8db11f922d4a217d8d16da27c479567e4b09ae`.

Both native and exported counts pass the ceiling of fewer than 220,000 triangles,
including helpers. The 86 foliage
meshes use one opaque shared `mat.botanical.shared` material with three leaf
color regions and one bark region in an atlas. This keeps one material primitive
per foliage source object. Existing trunk/stem material identity remains
`mat.source.000029`. Double-sided blade rendering makes leaf undersides visible
without alpha blending. The new color, normal and ORM masters are 1024 × 1024,
packed in Blender and recorded under `assets/textures/baked/botanical/`.
The corrected leaf palette uses approximate sRGB base values (61, 110, 22),
(77, 133, 31) and (48, 92, 15), with registered vein and surface variation.
The current color master SHA256 is
`9fddaff8cd6cef75c74f010157d9d1416c60218e945f79b8e5e6f743eebc749e`.
Normal and ORM master hashes remain unchanged by this color correction.

Original mesh datablocks and all prior embedded reports remain available for
reversible predecessor checks. `scene.botanical.json` and
`build/botanical/botanical-report.json` record the exact 96-ID allowlist, retained
mesh identities, before/expected states, local/world envelopes, plant groups,
material/image additions and file hashes. Delivery metadata may replace bounds
and triangle counts only for these validated source IDs; every untouched source
mesh keeps its original strict checks.

## Issues caught before acceptance

The initial candidate was rejected. Two implementation defects were corrected
before regenerating the candidate identified above:

- Inactive style objects exposed stale cached world matrices during generation.
  The fitting/scaffold calculations now derive world transforms recursively from
  parent transforms, parent inverse matrices and object basis matrices, so all
  three layouts receive the same calculation independent of active view layer.
- Reassigning original trunk custom normals as floating-point vectors caused
  Blender to re-encode their original signed 16-bit data. The appended mesh now
  retains the original encoded normal prefix exactly while adding branch data.

The subsequent geometry-valid candidate
`bc00616522d050e6283501521f227b0c0ed1147c5e29f82d344fdd30b2cac9b2`
passed native/export checks and 13 behavioral/data checks with 16 screenshots,
but visual review rejected its near-black leaf atlas. It was never promoted or
published. Its 90.416 MiB /113-allocation texture estimate belongs to that
historical browser run, not a completed acceptance of the final candidate.

The final revision corrects only the new atlas leaf colors and refreshes the
packed image correctly. Generated sRGB image pixels now receive encoded color
values, rather than darker linear shader factors. Refresh explicitly removes
the old packed image payload before writing and repacking, so newly written
external pixels cannot leave stale embedded bytes. Geometry, positions and
envelopes remain identical to the geometry-valid candidate. The new reopened
check binds all three color/normal/ORM file hashes and dimensions to their packed
masters, and requires the supplied external recipe to equal the embedded recipe.

No preservation tolerance was widened for these corrections. The current local
acceptance below applies only to the final candidate and delivery hashes above;
it does not turn the rejected dark-leaf visuals into an accepted result.

## Verification status

| Check | Current evidence |
|---|---|
| Pure geometry generation | 21 tests pass: seed reproducibility, ellipsoid/bounds/center, nondegenerate faces, shaped curved leaves, closed tapered branches, UV isolation and input rejection |
| Build/promotion guards | 7 cases pass: successful exact promotion/backup, missing/failed receipts, candidate mutation, browser/predecessor mismatch and safe optimization output prefixes |
| Repository tests at the geometry checkpoint | 306 Python tests and 6 botanical GLB validation tests pass |
| Production Blender source | Verified candidate promoted with the identity above; predecessor retained as a hashed backup |
| Reopened native validation | Final candidate passed with zero errors, expected-state differences, predecessor-projection differences or restoration differences; all three packed/external atlas bindings and recipe equality pass |
| Independent exported geometry | Both optimized delivery tiers pass, including protected arrays, allowed replacements, trunk prefixes, materials and all nine clips |
| Exact binary storage optimization | Both tiers pass; decoded data, encoded images and non-storage metadata remain identical before/after deduplication |
| Delivery sizes | Phone 14,247,628 bytes; desktop 41,645,812 bytes |
| Final browser and visual acceptance | 13 checks and 16 screenshots pass with zero browser errors; all eight matched pairs plus the live plant preview accepted in the in-app browser |
| Imported material texture estimate | 94,808,484 bytes /90.416 MiB across 113 upload allocation groups; exclusions below |
| Production promotion | Completed at 2026-11-25 02:27:20 UTC, receipt `build/botanical/promotion-receipt.json` |
| Public deployment | Sites version 4 succeeded; anonymous exact-asset/inventory/control checks and in-app public visual review pass |

The passing native check validates the allowed topology/envelopes, restores
the retained original mesh datablocks only in memory and compares the complete
projected state with the immutable, previously verified detail-stage state.
It then proves complete restoration of the botanical state. All 1,786 source
meshes remain present; 1,690 source meshes are untouched. Actual included,
visible and renderable source counts remain 882 / 914 / 852 across the three
style layers, with no missing or unexpected objects. Whole-plant extents range
from 99.3453% to 99.9330% of their originals, with zero measured expansion.

The independent GLB check covers both optimized tiers: 2,087 nodes, 1,786 source
meshes, all 96 declared botanical changes, 256 retained original trunk triangles,
5,328 protected original attribute arrays, 255 protected materials and all nine
animation clips/tracks. Its 1,767 protected exported meshes include the 1,690
untouched source meshes plus exported helpers. Exact data preservation applies
to protected content; the authorized vegetation topology intentionally differs.

`build/botanical/build-report.json` binds the accepted candidate, native/export
proofs, maps and delivery files by hash. The already-completed saved proof was
reused only for these identical candidate bytes. The production renderer is
staged with the accepted phone asset and local bundle `index-UbzUkDxR.js`;
neither staging nor local acceptance establishes publication. The final browser
report uses these same hashes. Hash-guarded promotion completed on November 24
locally (`2026-11-25T02:27:20.561110Z`) and retained the preceding source at
`build/botanical/previous-house.4fb2c4cf65f62db9c126fbaa763ecddc9a1f162f432d4bf7a7e56c49e3b2df11.blend`,
257,942,259 bytes with its original SHA256 unchanged.

## Accepted local delivery

| Texture tier | Raw GLB bytes | Optimized GLB bytes | Bytes removed |
|---|---:|---:|---:|
| Phone | 20,545,164 | 14,247,628 | 6,297,536 |
| Desktop | 47,942,552 | 41,645,812 | 6,296,740 |

The exact storage optimizer validates 5,777 buffer views, 5,664 decoded
accessors, 113 encoded images, 2,087 nodes, 1,863 mesh records, 256 materials
and nine clips in each tier. It only shares identical binary payloads; it does
not quantize, simplify, reindex geometry or re-encode images. The phone GLB is
2,647,448 bytes (22.82%) larger than the preceding surface-detail
version 3 because it contains the new branch/leaf geometry.

## Final local browser and visual acceptance

`build/verify/botanical-browser-report.json` passes all 13 checks with 16 matched
screenshots and zero browser errors. It binds the final production SHA256 and
optimized phone asset. Tests use that phone asset in 960 × 720 desktop and
390 × 844 emulated-touch viewports. Coverage includes all three styles in both
walk/orbit modes, unchanged source object transforms and protected bounds,
declared botanical bounds/counts, and all nine doors' endpoints, midpoints and
isolation. All 256 materials and 526 texture bindings pass, with 526 exact alpha
checks, 402 exact opaque PNG checks and zero UV probe error. JPEG RGB decoding
differences are excluded from exact pixel comparisons.

Matched views cover the whole tree and leaf detail, whole indoor plants and
leaf detail, all three indoor staging variants, and phone tree/plant views.
All eight original/new pairs and the live plant preview were accepted visually
in the in-app browser after the color correction. The earlier dark-leaf review
does not substitute for this final review.

The actual imported material audit estimates 94,808,484 bytes (90.416 MiB) across
113 Three.js Source/upload-cache groups with requested mipmaps. It is below the
provisional 128 MiB material-image ceiling. This is not measured total GPU memory;
it excludes environment, geometry, render targets, decoded CPU images and driver
overhead.

| Settled local sample, pixel ratio 1 | Main draw calls | Main triangles | Separate fullscreen passes |
|---|---:|---:|---:|
| Desktop living | 47 | 111,440 | 2 |
| Desktop tree detail | 182 | 124,306 | 2 |
| Emulated phone living | 46 | 111,672 | 2 |
| Emulated phone tree detail | 123 | 114,610 | 2 |

These are single renderer counter samples, not sustained FPS measurements.
Shadow draws are included only if updated in the sampled render; separate shadow
pass counters are not exposed. Post-processing target allocations are recorded
separately as 8,985,600 bytes desktop and 4,279,080 bytes at the phone viewport.

The fresh local production-preview load, before opening any comparison page,
recorded 14,604,784 encoded body bytes and 14,606,884 response-transfer bytes,
including the document, script/CSS, metadata, model, HDR and navigation worker.
Both observed values fall below the provisional 15,000,000-byte cold-transfer
target. This is local Chromium Performance-entry evidence with observed response
compression, not a public-CDN/mobile-network measurement. It excludes request,
TLS/protocol overhead and any resources absent from page Performance entries,
such as worker-internal requests. No first-playable latency or physical-phone
performance claim follows from these byte counts.

Passing reports are recorded under `build/verify/botanical-saved-report.json`,
`botanical-geometry-report.json` and the per-tier `botanical-*-optimization.json`
files. `botanical-browser-report.json` and the production promotion receipt now
pass for the same final bytes. Public deployment and anonymous verification also
pass. Build and
promotion receipts live under `build/botanical/`. Root commands and overwrite
behavior are documented in [README](../README.md#build-botanical-branches-and-leaves).
No model download size is a total website-transfer or GPU-memory measurement.
Physical iPhone Safari/Android Chrome, sustained FPS and background/resume
qualification remain outstanding.

## Public version 4

`build/sites/botanical-publication-receipt.json` records successful publication
at `2026-11-25T02:28:11.791184Z` (November 24 locally):

- URL: [Home — Interactive Walkthrough](https://home-walkthrough-dg-2026.mellybih.chatgpt.site/).
- Site version: 4, `appgprj_6b062a1f57dc8191a9b2ec5b2210fdfd~appgver_77ddecfbd3a081918097d8136ed04a91`.
- Deployment: `appgdep_6b0647b49ed081918c3efe16b9c66ccc`, status `succeeded`.
- Published source commit: `b721b50580f4000acb8ae18252af124175ac6c40`.

The fresh anonymous 390 × 844 Chromium smoke check passed at
`2026-11-25T02:29:06.582Z`, recorded in `build/verify/botanical-hosted.json`.
The document, bundle, GLB and HDR returned HTTP 200. The hosted model is the
14,247,628-byte final phone asset with SHA256 listed above. Bundle
`index-UbzUkDxR.js` is 707,268 bytes with SHA256
`f7cc7a0b4f02bd5257d47346b0947e93503c6992c86b88d099d6d01190326784`.
The unchanged 222,185-byte HDR has SHA256
`1791fc8951288e79d184469340b08300361de99e9843f0bbc12a844de3bd1030`.
Loaded inventory is 1,786 source meshes /218,217 triangles. Mode/style menus and
simultaneous touch movement/look with cancellation pass, with zero browser errors.

The actual published tree and plant were reviewed in the in-app browser. Public
plant proof is `build/verify/botanical-public-plant.jpg`; the anonymous living-room
capture is `build/verify/botanical-public-living.png`. These checks establish the
updated public review link and asset identity, not physical-phone qualification.
