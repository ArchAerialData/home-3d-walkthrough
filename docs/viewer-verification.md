# Production viewer verification

Status: production viewer version 7 published, 2026-11-24; fresh anonymous verification passes. [Open the public walkthrough](https://home-walkthrough-dg-2026.mellybih.chatgpt.site/). See decisions [0008](decisions/0008-phone-first-public-viewer.md), [0011](decisions/0011-caillou-tv-presentation.md) and [0012](decisions/0012-caillou-furniture-and-bottles.md).

The static viewer uses Three.js 0.187.0 and Vite 8.3.8. It loads one verified phone-tier GLB on every device, including all three styles. Lazy style assets, KTX2 and real-device performance qualification remain outstanding. The original HTML remains untouched; the authorized botanical stage now refines vegetation topology in Blender.

The next rendering-clarity/depth candidate is in progress under
[decision 0013](decisions/0013-rendering-clarity-depth.md). It preserves version-7
geometry and placement while increasing bounded render resolution, improving
texture filtering/delivery and correcting verified coplanar opening surfaces.
Its new acceptance and release evidence belongs in
[clarity verification](clarity-verification.md); version-7 checks below remain
the last completed public checkpoint.
The subsequently requested wooden exterior leaves are a separate pending
Caillou overlay under [decision 0014](decisions/0014-caillou-exterior-doors.md),
bound to three existing hinges. Their native/runtime/visual acceptance is tracked
in [exterior door verification](exterior-doors-verification.md).

## Version 7 Caillou furniture and bottles

Version 7 published at `2026-11-25T03:27:00.761885Z` (November 24 locally),
commit `e5281716900c4c09b4f914ec72637b69d4d1e4d2`, deployment
`appgdep_6b065580705c819197ad1bfdc1078d88`. Receipt
`build/sites/caillou-furniture-publication-receipt.json` binds the saved version.
The unchanged house/TV assets are joined by a revised furniture placement
manifest and 127,676-byte bottle overlay. Only Caillou hides the ottoman/cup,
translates the 15 declared chair/table/lamp meshes and shows five bottles.
Original layouts and source geometry/materials remain preserved.

Native/reopened/staging checks, 321 Python tests and 37 web tests pass.
`build/verify/caillou-furniture-local.json` passes 14 checks/seven screenshots;
`build/verify/caillou-furniture-hosted.json` passes 13 anonymous checks/three
screenshots at `2026-11-25T03:28:23.197Z`, both with zero browser errors.
Hosted desktop/phone-sized contexts verify exact house/TV/bottle/HDR/bundle
hashes, source transforms, the added chair footprint, restricted selection,
framing, navigation and touch controls. Matched local previous/new furniture and
bottle views were accepted in-app; the public seating corner was also inspected,
with proof at `build/verify/caillou-furniture-public.jpg`.
See [Caillou verification](caillou-verification.md) for exact identities and scope.
These checks do not qualify physical iPhone/Android performance.

## Version 6 Caillou-only presentation and chair placement (historical)

Version 6 published at `2026-11-25T03:08:50.336282Z` (November 24 locally),
commit `7b3512c46ae62aa9e773a5a5e668dabe0f51003b`, deployment
`appgdep_6b06513e25ec81918139dc31b62e05b0`. The receipt is
`build/sites/caillou-only-publication-receipt.json`. Bundle `index-DYdyY0_S.js`
is 718,914 bytes, SHA256
`b06468e441929201a4ff6c2785aa8d8678d48dea4a46df7f9676bbe73dbfc84d`.

The locally accepted TV update makes Caillou's Plan the default presentation,
adding a separate 253,700-byte TV overlay and a saved chair-placement manifest
to the unchanged botanical base. Only the ten declared chair component world
transforms change in Caillou, with one added geometry-derived collider; original
layouts/transforms/collision lists are retained and restore with the flag disabled.
The user's later request temporarily exposes only Caillou through a reversible
flag, hiding the layout selector and routing URL/API selections to it.
Its native/reopened and independent staging checks pass. Final local browser
acceptance passes 12 checks and five screenshots with zero errors; the earlier
in-app TV/menu, phone and same-camera original-TV comparison were also accepted. The final
camera is a collision-safe screenshot reconstruction, not recovered app state.
Details, hashes and commands are in [Caillou verification](caillou-verification.md).
The final local default/menu and matched chair before/after views were also
accepted in-app. `build/verify/caillou-only-hosted.json` passes 11 checks and
three screenshots at `2026-11-25T03:10:14.136Z`, with zero browser errors.
Fresh anonymous desktop/phone contexts verify HTTP 200/exact model, HDR,
overlay and bundle hashes; restricted UI/URL/API selection, ten chair transforms,
added collider, console alignment, room/reset/sharing and touch/cancel pass.
The actual public TV-facing view and hidden menu were inspected in-app;
proof is `build/verify/caillou-only-public.jpg`. Physical-device qualification
remains open.

Version 5 was the preceding multi-presentation TV release, published at
`2026-11-25T02:51:14.217225Z`, commit
`158a80a0f6d13f09ff5e1491afda5f3c74265d26`, deployment
`appgdep_6b064d1e3e2c81919ce7b299cb9d6dd8`. Its receipt is
`build/sites/caillou-publication-receipt.json`. Version 6 supersedes it with the
temporary presentation restriction and separately authorized chair move.

## Version 4 botanical update (historical)

Version 4 published at `2026-11-25T02:28:11.791184Z` (November 24 locally), source
commit `b721b50580f4000acb8ae18252af124175ac6c40`, deployment
`appgdep_6b0647b49ed081918c3efe16b9c66ccc`. The receipt is
`build/sites/botanical-publication-receipt.json`.

The current phone GLB is 14,247,628 bytes, SHA256
`6358e2182d798f3d8f82dffbe7d15f84c0ec0f4a84a82b1261eb3edcf2daefc7`.
It contains 6,296 individual leaves and connected branches on 96 authorized
existing components, with all other source geometry, placements, plant envelopes
and layouts protected. Source inventory remains 1,786 meshes; triangles now total
218,217. The corrected-color production Blender SHA256 is
`3f6f8f43280ed83db627ab1504c4d1e6f838756828565292fb80560cdaa52be1`.

Thirteen local browser checks and 16 screenshots pass; all eight matched pairs
and the live plant preview were accepted in-app. The imported material allocation
estimate is 90.416 MiB across 113 groups, excluding environment/geometry/render
targets/drivers. Local phone living/tree-detail main draw samples are 46/123 plus
two fullscreen passes. A fresh local preview recorded 14,606,884 response-transfer
bytes; this is neither public-network nor physical-phone performance evidence.
See [botanical verification](botanical-verification.md) for exact scopes.

`build/verify/botanical-hosted.json` passes a fresh anonymous phone-viewport check
at `2026-11-25T02:29:06.582Z`: HTTP 200, exact final model/HDR/bundle hashes,
inventory, styles/modes and simultaneous touch/cancel, with zero browser errors.
Bundle `index-UbzUkDxR.js` has SHA256
`f7cc7a0b4f02bd5257d47346b0947e93503c6992c86b88d099d6d01190326784`;
the HDR remains unchanged. The actual public tree and plant were inspected in-app.
Current plant proof: `build/verify/botanical-public-plant.jpg`. Real-device and
sustained-performance qualification remain open.

## Version 3 natural-detail update (historical)

Version 3 was published successfully on November 24, 2026, at
`2026-11-25T01:54:20.212272Z`. Its source commit is
`c669253477bfa67c76142d12af35895be1f94eb9` and deployment is
`appgdep_6b063fc5d18881919cb01c87559f488e`. Receipt:
`build/sites/detail-publication-receipt.json`.

The version 3 phone GLB was 11,600,180 bytes with SHA-256
`edbe483d2c1c47d0258ed64cc89acf041b57cf50de28de838b601c992cd9c8d2`.
The daylight HDR is unchanged. Bundle `index-BL8bpjpy.js` has SHA-256
`7df17293a3c0d65ee21009bf4950d78d3c0318eebb4a42036e952578d25c393a`.
All original geometry, layouts and door animation data remain exact; 13 browser
checks and 16 matched screenshots passed. Its material audit covered 526
texture bindings and 402 exact opaque PNG checks, with zero UV error and a
90.416 MiB material-image allocation estimate. See
[natural-detail verification](detail-verification.md) for scope and exclusions.

Fresh anonymous hosted checks passed at `2026-11-25T01:55:06.813Z`: HTTP 200 and
exact bundle/model/HDR hashes, scene inventory, walk/orbit and style controls,
simultaneous touch movement/look and cancellation, with zero browser errors.
`build/verify/public-viewer-hosted.json` records this historical run. The published
viewer was also visually checked in the in-app browser. Version 3 scene proof:
`build/verify/detail-public-living.png`. Real-device qualification remains open.

The following initial implementation evidence is historical; current delivery
sizes and material counts are recorded above.

## Initial asset and runtime evidence

The source retains 1,985 original nodes, 1,786 source meshes, 114,533 triangles, all 97 original image records, nine swinging doors and seven static panels. The production loader verifies geometry and original-open bounds before ready. Walk mesh counts are 882 / 914 / 852; orbit hides the original 65 roof meshes, giving 817 / 849 / 787. Active original colliders are 51 / 52 / 51. All six states passed independent ID-based checks, including actual batch/ancestor visibility. Helpers remain hidden.

Runtime batching combines 1,549 eligible meshes into 109 batches, retaining source ranges and animation/material/style/roof boundaries. Maximum measured position error is 5.914e-7 m, below the 1e-4 m tolerance. The initial living-room view reported 47 main-pass calls, 30,112 triangles and two fullscreen passes at DPR 1. These are one camera's statistics, not a whole-scene or phone performance guarantee.

The native production material audit passed 256 materials, 515 texture bindings with exact alpha checks, and 393 exact opaque PNG pixel checks. Independent per-map UV probes have zero error. Material factors, UV channels, orientation and color spaces match the export. JPEG RGB decoder variation is excluded from exact pixel comparisons; alpha remains checked. Derivative-tangent normal scale follows the pinned GLTFLoader convention.

| Delivered asset | Bytes | SHA-256 |
|---|---:|---|
| `house-mobile.glb` | 14,667,108 | `890cca4878daf2b6547e59e7673e3354d738a2283a424893f99b858c057f9f4a` |
| `daylight.hdr` | 222,185 | `1791fc8951288e79d184469340b08300361de99e9843f0bbc12a844de3bd1030` |

## Local browser coverage

Independent tests used fresh anonymous headless Chromium contexts against the static production preview on port 4175: desktop 1440×960, touch 390×844, landscape 844×390 and narrow 360×780. Automated transitions used reduced motion; separate controls tests cover animated routes and worker behavior.

| Area | Observed result |
|---|---|
| Styles and roofs | All three styles in walk/orbit passed exact visible IDs and collider membership in desktop and phone viewports. |
| Rooms/menu | All 15 room choices exercised on desktop across preserved runs; five representative choices on phone. Help/menu and 44px targets passed. Pure controls tests cover all room/style navigation targets. |
| Desktop input | Keyboard movement, mouse look, orbit zoom and menu cancellation of held movement passed. |
| Phone input/layout | Simultaneous joystick/look, touch cancellation, pinch, portrait/landscape/narrow sizing and overlap checks passed. |
| Doors | All nine closed/midpoint/original-open poses and unrelated-mesh isolation passed using deterministic animation-progress hooks. In-app browser inspection separately clicked the visible French entry leaf closed/open through the actual canvas raycast. |
| Reset | Both selected modes restore their canonical camera, retain the mode and restore all doors to original-open poses. |
| Robustness | Desktop/phone WebGL context-loss message/retry and an intentionally failed model request with visible error/retry passed. No unexpected browser errors. |
| Delivery | Model/environment response hashes and lengths match. Initial encoded Chromium transfer was 15,011,470 bytes, slightly above the provisional 15 MB target. |
| Visual review | In-app browser inspection compared all three orbit layouts with the original artifact; viewport aspect differed. Desktop style and phone walk/orbit screenshots are in `build/verify/public-viewer-local-screenshots/`. |
| Real devices | Physical iPhone Safari, Android Chrome, sustained FPS, mobile-network loading and OS background/resume have not been tested. |

Initial ready times were 10.53 seconds desktop and 8.85 seconds in the phone-sized Chromium context on this machine. Software-rendered test conditions are not a real-phone/network benchmark. GLB size does not measure GPU memory; see [refinement verification](refinement-verification.md) for texture estimates.

Hash-bound combined evidence is in `build/verify/public-viewer-readiness.json`, linking functional, reset and material reports. The raw functional report retains one superseded test failure: it incorrectly expected Reset View to switch orbit into walk. The corrected focused test verifies both modes and exact canonical camera restoration without an app change. The main driver is corrected for future runs.

Some early non-navigation Playwright clicks completed in the UI but stalled on its scheduled-navigation barrier. The driver now uses `noWaitAfter` for those controls plus bounded explicit application-state waits; actual reloads retain navigation waits. Passed style/material/room evidence was retained across the final build change, which only fixed zero-distance route completion and added QA hooks. That edge has focused regression coverage. The final viewer has 23 passing tests; the existing pipeline has 193 Python and eight earlier Node tests, plus a passing asset-staging check.

## Initial publication record

Public URL: [home-walkthrough-dg-2026.mellybih.chatgpt.site](https://home-walkthrough-dg-2026.mellybih.chatgpt.site/).

Sites project `appgprj_6b062a1f57dc8191a9b2ec5b2210fdfd` has public access, with binding `web/.openai/hosting.json`. Version 2 deployed successfully at `2026-11-25T00:58:03.982552Z` (November 24 locally), deployment `appgdep_6b06329133c88191ad64440718a74215`. Its isolated source commit is `b8f955da08092b45f802c8753b2db7099e87044a`; main bundle `index-BCMMH9HG.js`; local index SHA-256 `e38621f2d2e6b9aa95e54684cd7c03e8172b70614c0817faab02c1ffa35e1cb9`. Receipt: `build/sites/publication-receipt.json`.

A fresh anonymous 390×844 touch-enabled Chromium context reached the actual public page with HTTP 200 and no sign-in. The served JS bundle, GLB and HDR hashes match the local tested build. Ready-state inventory, walk/orbit, style menu, simultaneous joystick/look and touch cancellation passed with zero page errors. Evidence: `build/verify/public-viewer-hosted.json`, completed `2026-11-25T01:00:44.672Z`. The public page was also visually inspected in the in-app browser. These hosted checks supplement local coverage; they do not establish physical-phone performance.

Published living-room phone proof: `build/verify/public-viewer-published-living-phone.png` (390×844 CSS pixels, original Oxblood & Olive style). It was captured from the public URL after the hosted checks.

## Reproduction

After reproducing the base exports with `npm run export:botanical` and the TV/placement supplements with `npm run caillou` as documented in the root README:

```powershell
npm run web:build
npm run web:test
npm --prefix web run preview
```

In another terminal:

```powershell
node scripts/build/verify_caillou_viewer.mjs
```

This checks current Caillou framing, restricted selection, chair placement and a local reversible original-layout fixture. For botanical-only reconstruction checks, stage `--stage botanical` without the Caillou supplement and run the historical botanical verifier with the reference server on port 4174. Earlier verifier results do not substitute for current presentation checks.

For the current public deployment check, run `node scripts/build/verify_caillou_viewer.mjs "https://home-walkthrough-dg-2026.mellybih.chatgpt.site/"`. It verifies fresh anonymous page/assets and the restricted presentation controls without changing public configuration.

`npm run web:stage` prepares `build/sites/home-viewer/` with viewer source, static output and verified delivery assets. It does not upload the authoring Blender file. Authoring binaries remain under Git LFS; the publication project is separate from the future GitHub source host.


## Version 8 low-load release

The clarity/depth and exterior-door update is published at the same public URL.
Receipt: `build/sites/clarity-publication-receipt.json`. Source commit
`d1482657ee3184360990ef8b1426e5ca83139fe2`; bundle `index-C3a1MJWW.js`.
The user reported PC crashes/restarts during testing and requested publication
without intensive work. Heavy checks were stopped; no renderer was reopened.
`build/verify/clarity-hosted-delivery.json` passes 19 anonymous sequential HTTP
checks with exact served hashes. This does not certify hosted controls,
physical-phone performance or completion of the interrupted browser suite.
See `docs/clarity-verification.md` for completed build/native/unit/visual evidence
and the outstanding verification limits.
