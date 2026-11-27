# Caillou's Plan verification

Status: the furniture/bottle follow-up in
[decision 0012](decisions/0012-caillou-furniture-and-bottles.md) is locally accepted:
native/reopened, independent staging and all 14 browser checks pass, with matched
visual review complete. Sites version 7 is published; all 13 fresh anonymous
hosted checks pass and the public seating corner was reviewed in-app. The preceding TV/chair version-6 release passed its own
checks under [decision 0011](decisions/0011-caillou-tv-presentation.md), retained
below as historical evidence.

## Accepted and published furniture and bottle follow-up

The later user request applies only to Caillou: remove its green round ottoman,
shift the chair, floor lamp and round table left toward the sofa, replace the
cup with a Smirnoff Ice bottle, and place a few additional bottles out of the
main view. Separate Blender supplements and explicit placement/visibility
records implement these exceptions without rewriting the house source, base
GLB or any original layout. The long media console stays centered and unchanged.

The schema-2 furniture reports `build/caillou/placement.json` and
`build/caillou/placement-saved-report.json` pass with zero errors, unchanged
geometry/materials and 15 translated source meshes across six roots. The saved
`source/blender/caillou-placement.blend` is 33,489,713 bytes, SHA-256
`39b3d4c9804d696a0aa6ed21f7dbf3525f153876ce045446edd78af1fbd998c9`.
The house and TV source/export hashes remain unchanged.

| Assembly | Source mesh IDs | Absolute glTF-world translation (meters) |
|---|---|---|
| Chair, root `source.group.000503` | `.000504`–`.000513` | `[-0.6993716955184937, 0, 1.1986726522445679]` |
| Round table, two mesh roots | `.000514`–`.000515` | `[-0.48767995834350586, 0, 0.8534400463104248]` |
| Floor lamp, three mesh roots | `.000517`–`.000519` | `[0, 0, 0.6096000671386719]` |

All abbreviated mesh IDs above use the prefix `source.mesh`. Compared with
version 6, the chair moves another two feet in HTML negative X toward the sofa;
the lamp moves two feet in that direction from its source position. The table
moves 2.8 feet in negative X and 1.6 feet in negative Z for rug clearance.
The absolute chair delta supersedes version 6 only in Caillou. Ottoman
`source.mesh.000502` and cup `source.mesh.000516` are hidden only there.
None of the removed/moved objects has an original source collider. Original
collision lists remain intact; the existing Caillou chair footprint becomes
`[3.7958592255, 7.5437101166, 3.2369993881, 6.9751999197]` in HTML feet.
The native clearance check covers 865 other meshes per assembly, finds no
non-support AABB overlaps and retains original floor contact. Minimum recorded
chair gaps are 0.342839479 m to the sofa and 0.086886846 m to the side table.

The bottle supplement contains five 0.233 m-high bottles, 15 mesh objects and
6,600 triangles, sharing three mesh datablocks, three materials and one label
image. The main bottle replaces the cup on the moved side table; four additional
bottles sit on the kitchen counter, entry ledge, bedroom-3 desk and laundry
shelf. IDs `caillou.bottle.01`–`caillou.bottle.05` and exact support/bounds records
are in `build/caillou/bottles.json`. All five support checks pass; native checks
against 882 source meshes per bottle report no intersecting source objects.
The final reopened report `build/caillou/bottles-saved-report.json` passes with
zero errors and matching source/export identities.

| Bottle artifact | Bytes | SHA-256 |
|---|---:|---|
| `source/blender/caillou-bottles.blend` | 406,521 | `03ffe2ed09ec65c83d76a166fda81f002ed832f45e8f3b615bcd88bbaf28cccc` |
| `build/caillou/caillou-bottles.glb` | 127,676 | `8b146250f4c0f5b66cd8fefe7c1d1997bb00e8ad8b37c5522cdd6ec91eb0a7fd` |

The project-authored geometry uses an opaque glossy approximation of frosted
glass/drink, a metal cap and curved labels; it needs no transmission or alpha
blend pass. The official 408 × 822 Smirnoff Ice label is packed in Blender and
exported as a quality-90 JPEG. Its source/copyright record is
`assets/textures/source/caillou-bottles/SOURCE.md`: the artwork is not CC0, and
attribution is not a separately granted license. The native closeup was reviewed
for the requested recognizable label, neck and cap.

`build/caillou/staging-report.json` passes independent source/export/configuration
binding checks for the frozen supplements and unchanged base/TV assets. The
production build succeeds with bundle `index-B81BzO4D.js` (719,406 bytes,
SHA-256 `2b55a67f381d33ca6d456b9baf6940f0ba6a5af7a3fe0b15e93aacd9a83ec0ff`).
The unit-test checkpoint is 321 Python and 37 web tests passing.

`build/verify/caillou-furniture-local.json` passes at
`2026-11-25T03:26:12.676Z` with 14 checks, seven screenshots and zero browser
errors. It verifies the two hidden source objects and five bottles, exactly
15 authorized source transforms, unchanged console, matching chair collision
footprint, restricted UI/URL/API selection, desktop/phone default framing,
room/reset/sharing and simultaneous touch/cancel. The local unlocked fixture
restores the original layouts/furniture and removes the bottles. Received
house, HDR, TV, bottles and bundle bytes match the expected hashes in both
desktop and phone-sized contexts.

The in-app browser review accepted the matched version-6/new seating corner and
the bottle closeup. Evidence under `build/verify/` is
`caillou-furniture-local-desktop-default.png`, `-phone-default.png`,
`-phone-landscape.png`, `-chair-after.png`, `-bottle-detail.png`,
`-chair-before.png` and `-previous-caillou.png` (all use the same
`caillou-furniture-local` prefix).

Sites version 7 published successfully at `2026-11-25T03:27:00.761885Z`
(November 24 locally) at the existing public URL. Receipt
`build/sites/caillou-furniture-publication-receipt.json` binds source commit
`e5281716900c4c09b4f914ec72637b69d4d1e4d2`, saved version
`appgprj_6b062a1f57dc8191a9b2ec5b2210fdfd~appgver_a9eb60101b1081919157d8f513a0daf2`
and successful deployment `appgdep_6b065580705c819197ad1bfdc1078d88`.
Fresh anonymous report `build/verify/caillou-furniture-hosted.json` passes at
`2026-11-25T03:28:23.197Z`: 13 checks, three screenshots and zero browser errors.
Desktop and phone-sized contexts receive exact house/TV/bottle/HDR/bundle hashes
with HTTP 200. The report confirms Caillou-only UI/URL/API restrictions, all
15 authorized source transforms, hidden ottoman/cup, five-bottle inventory,
matching chair footprint, default framing, room/reset/sharing and touch controls.
Hosted screenshots are `caillou-furniture-hosted-desktop-default.png`,
`caillou-furniture-hosted-phone-default.png` and
`caillou-furniture-hosted-phone-landscape.png` under `build/verify/`.
The actual public seating corner was inspected in the in-app browser; its proof
image is `build/verify/caillou-furniture-public.jpg` (196,328 bytes).
Browser emulation is not physical-phone qualification. The
127,676-byte bottle download and 6,600 added triangles are known; no fresh total
cold-transfer, imported-texture allocation or sustained-FPS result is claimed
for this revision. Historical botanical measurements exclude these supplements.

Except for the current reproduction instructions at the end, the remainder of
this document records the accepted version-6 checkpoint;
its hashes, screenshots and counts must not be attributed to this new update.

## Protected base and separate asset

Caillou's Plan is the default presentation, based on original style 0.
It replaces only the visible TV frame `source.mesh.000531` and screen
`source.mesh.000532`. The separate overlay contains two meshes and 24 triangles,
replacing the original pair's 24 triangles. All three original layouts remain
intact in the project. A later user instruction temporarily exposes only
Caillou: `presentations.singleDisplay=true` hides layout selection and redirects
old numeric links and viewer selection APIs to it. Clearing the flag restores
the original `0`/`1`/`2` mappings, TV and chair placement. The saved house/base
GLB remain unchanged; only Caillou applies the separately authorized chair
translation and its added collision footprint described below.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `source/blender/house.blend` (unchanged) | 269,544,945 | `3f6f8f43280ed83db627ab1504c4d1e6f838756828565292fb80560cdaa52be1` |
| Botanical phone GLB (unchanged) | 14,247,628 | `6358e2182d798f3d8f82dffbe7d15f84c0ec0f4a84a82b1261eb3edcf2daefc7` |
| `source/blender/caillou-tv.blend` | 8,396,149 | `425be712842861c0f5642f061923039c70c093625738cd26e2483155274f03b4` |
| `build/caillou/caillou-tv.glb` | 253,700 | `f198c55e11ee31150d59b4bf06e5401a8e9a5fe6cb26e22e3994913472510890` |
| `source/blender/caillou-placement.blend` | 23,713,466 | `2c951bb5e284003e8f50a3992e2c16a3ef0cef095571e5126e54b399eb8913a8` |
| App `index-DYdyY0_S.js` | 718,914 | `b06468e441929201a4ff6c2785aa8d8678d48dea4a46df7f9676bbe73dbfc84d` |

Native report `build/caillou/overlay.json` and reopened report
`build/caillou/saved-report.json` pass with zero errors. The width/height scale
is 1.70 about HTML bottom `y=3 ft`, center `z=16.6 ft`; depth is unchanged, with
`0.015 ft` forward clearance. The top reaches `8.899 ft`. Checks against 880
other active source meshes find no triangle/box intersections; minimum beam
clearance is `0.01460981369 m`. A 1.80 scale was rejected for beam collision.

Independent `build/caillou/staging-report.json` verifies the unchanged base
hashes, saved-source/export bindings, exact two-object replacement inventory,
24 triangles, artwork bytes and placement recipe. Maximum exported bounds
error is `0.00000128024 m`, below its `0.00001 m` threshold. The GLB packs the
official 1024 × 576 GTA VI JPEG and 128px frame normal/ORM derivatives. Source
attribution and copyright are in `assets/textures/source/caillou-tv/SOURCE.md`;
the artwork is not CC0. No house re-export or production house overwrite occurs.

## Chair placement and console alignment

The user's additional request moves chair root `source.group.000503`, exactly
ten meshes `source.mesh.000504`–`source.mesh.000513`, three feet backward along
its original local axis toward the window. The saved glTF-world translation is
`[-0.6993716955184937, 0, 0.5890727043151855]` meters, equivalent to HTML
`[-1.9326532293805299, 0, -2.294526560100045]` feet. Rotation, scale, geometry,
UVs, materials and child transforms are retained. A separate Blender placement
source produces the manifest; the viewer reuses the existing chair geometry
without another mesh download.

`build/caillou/placement.json` and `placement-saved-report.json` pass with zero
errors. Checks against 872 other active meshes find no non-support AABB overlaps;
original floor contact remains. Gaps are 0.300837457 m to the window bench and
0.078117847 m to the floor lamp. The original had no chair collider, so Caillou
adds only `caillou.armchair`, using its translated geometry bounds in HTML feet:
`[5.7958586635, 9.5437095547, 3.2369993881, 6.9751999197]`. Original colliders
remain unchanged. Selecting an original layout with the temporary lock disabled
restores exact original transforms and removes this extra footprint.

The media console (`source.mesh.000520`–`source.mesh.000527`) was already
centered under the TV at HTML `z=16.6 ft`. Measured center difference is
`0.000000391107 ft`; its translation remains `[0, 0, 0]`.

## Camera and browser acceptance

`config/caillou-plan.json` reconstructs the requested TV-facing screenshot from
known TV corners, original 5.4-foot eye height and 72-degree field of view.
The final collision-safe pose fits the measured corners within 2.069 pixels
at 837 × 840. An earlier unsafe estimate was discarded. This is a constrained
visual reconstruction, not a recovered internal browser camera state.

Portrait 390 × 844 retains the same camera position/orientation and horizontal
framing using a measured vertical FOV of `114.901004°`. The adaptation is capped
at 120° and belongs to this captured walk view; choosing a room restores normal
walk framing. Reset in Caillou's Plan restores the TV view. Sharing that default
view omits a room override; explicit room links still select the named room.

Before the temporary single-display restriction, `build/verify/caillou-local.json`
passed nine checks with zero browser errors and
four screenshots. It covers default pose/TV-only replacement, all three original
layouts in walk/orbit, source transforms, original numeric links, sharing,
room selection/reset, simultaneous touch movement/look and cancellation. The
desktop and phone responses match the final overlay, base model, HDR and bundle
hashes. The root agent reviewed the oversized TV/menu in the in-app browser, plus the
phone image and original-size TV at the same reconstructed camera.

Evidence images:

- `build/verify/caillou-local-desktop-default.png`
- `build/verify/caillou-local-desktop-original-tv-same-view.png`
- `build/verify/caillou-local-phone-default.png`
- `build/verify/caillou-local-phone-landscape.png`

Final `build/verify/caillou-only-local.json` passes 12 checks with five screenshots
and zero browser errors. It verifies exactly the ten chair translations, unchanged
console and other source transforms, Caillou-only UI/URL/API selection, desktop
and phone TV framing, sharing, room/reset behavior and simultaneous touch/cancel.
A local fixture with only `singleDisplay=false` verifies restoration of the
original chair and layouts; the published configuration remains restricted.
Final images are `caillou-only-local-desktop-default.png`,
`caillou-only-local-phone-default.png`, `caillou-only-local-phone-landscape.png`,
`caillou-only-local-chair-before.png` and `caillou-only-local-chair-after.png`
under `build/verify/`.

The final checkpoint has 320 passing Python tests and 35 passing web tests. These
browser viewports do not establish physical iPhone/Android performance. The
253,700-byte overlay is an additional download; its size is not a measurement
of total cold transfer, GPU memory or sustained FPS.

## Publication

Sites version 6 published successfully at `2026-11-25T03:08:50.336282Z`
(November 24 locally) at
[the existing public URL](https://home-walkthrough-dg-2026.mellybih.chatgpt.site/).
Receipt `build/sites/caillou-only-publication-receipt.json` records source commit
`7b3512c46ae62aa9e773a5a5e668dabe0f51003b`, saved version
`appgprj_6b062a1f57dc8191a9b2ec5b2210fdfd~appgver_aaf0aa9b7e0c8191a60a1f71fa6ac747`
and deployment `appgdep_6b06513e25ec81918139dc31b62e05b0`.
The final local default, hidden layout menu and matched chair before/after views
were accepted in the in-app browser. The published TV-facing view and hidden
layout menu were also inspected there; actual public proof is
`build/verify/caillou-only-public.jpg` (124,018 bytes).

`build/verify/caillou-only-hosted.json` passed at `2026-11-25T03:10:14.136Z`
with 11 checks, three screenshots and zero browser errors. Fresh anonymous
desktop and phone-sized contexts received the exact final house GLB, HDR,
TV overlay and bundle with HTTP 200 and matching hashes. Caillou-only UI/URL/API
selection, the ten chair transforms and added collider, console alignment,
default framing, room/reset/sharing and simultaneous touch/cancel pass.
Hosted screenshots are `caillou-only-hosted-desktop-default.png`,
`caillou-only-hosted-phone-default.png` and
`caillou-only-hosted-phone-landscape.png` under `build/verify/`. These are
browser emulation results, not physical-phone qualification.

Version 5 was the preceding multi-presentation TV update, published at
`2026-11-25T02:51:14.217225Z`, commit
`158a80a0f6d13f09ff5e1491afda5f3c74265d26`, deployment
`appgdep_6b064d1e3e2c81919ce7b299cb9d6dd8`. Its receipt is
`build/sites/caillou-publication-receipt.json`; it is superseded by the user's
Caillou-only restriction and chair move. Its earlier local evidence is retained
above and does not substitute for the final release checks.

## Reproduction

After the unchanged botanical base exports and original extraction records are
available:

```powershell
npm run caillou
npm run web:build
npm run web:test
npm --prefix web run preview -- --host 127.0.0.1 --port 4175
node scripts/build/verify_caillou_viewer.mjs
```

The build creates/reopens all three separate TV, furniture-placement and bottle
Blender sources while guarding the house and existing TV artifacts. For an already verified TV
source and existing overlay receipt, `npm run export:caillou` preserves the TV
`.blend` bytes. `npm run caillou:placement -- --verify-existing` rechecks the saved
placement without rebuilding it; omit the option to rebuild that separate source.
`npm run caillou:bottles` builds/checks the bottle supplement after the placement
support record is available; `npm run caillou:bottles -- --verify-existing`
rechecks its saved source/export. Asset staging appends the verified overlays and placement/presentation metadata
after staging the unchanged botanical base. Sites staging/publication remains
separate from building.

Check the published build with
`node scripts/build/verify_caillou_viewer.mjs "https://home-walkthrough-dg-2026.mellybih.chatgpt.site/"`.
