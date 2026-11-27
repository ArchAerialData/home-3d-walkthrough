# Roadmap

Vehicle interaction prompts and fitted signal correction: published as Sites version 24 under decision 0032. 58 web/321 Python tests and 25 anonymous delivery checks pass; bounded visual review completed.

Vehicle brake/reverse lights, open-ground driving and driver view: published as Sites version 23 under decision 0031. 58 web/321 Python tests and 26 anonymous exact-file checks pass. Bounded visual review completed; continuous/real-phone qualification remains outstanding.

Arcade Lexus driving: published as Sites version 22 under decision 0030. See docs/driving-verification.md.

Night mode, outdoor luminaires and centered Bailey coffee tables: published as Sites version 21 under decision 0029.

Bailey TV-facing chair/dining clearance: published as Sites version 20 under decision 0028.

Bailey wall/seat alignment (2026-11-26): published as Sites version 19 under decision 0027.
Measured media-wall center, 3 cm sofa back gap, table-facing lounge chairs and
aligned sofa artwork verified numerically and in sequential still views.

Bailey placement polish (2026-11-26): published as Sites version 18 under decision 0026. Group the
reading chair, lamps and side table with the seating rug; reserve a clear entry
circulation band, check actual furniture footprints and retain all detail.

Bailey quality/circulation revision (2026-11-26): published as Sites version 17 under decision 0025. TV, doors, supports, PBR detail, dining aisle and primary bedroom clearance corrected. Low-load still-frame and route checks only.

User-supplied 2012 RX350 local rig (2026-11-26): done. Four existing door groups
rigged without mesh/UV/normal/material edits; stray tire/rim hidden recoverably
and excluded from GLB. Native/reopen and exported independent animations pass.
See `docs/imported-lexus-verification.md`. Public version 13 is unchanged; the
full-detail imported candidate is 25 MB and not yet integrated for web delivery.

Shed and side walkway (2026-11-26): done, published version 13 under decision 0020. Move shed
against wooden side fence, remove chain-link, add clear traversable left passage.
Combined with decision 0021's revised RX350 panels/wheels/details and corrected
US left-hand-drive steering and side labels. Native door clearances, 41 lightweight
web tests, 321 Python tests and 21 anonymous hosted hash checks pass. Receipt:
`build/sites/shed-car-publication-receipt.json`.

Satellite yard and gentler lighting (2026-11-26): done, published version 12,
decision 0019. 41 renderer-free web tests, 321 Python tests, native/export
verification and 21 anonymous hosted hash checks pass. Receipt:
`build/sites/yard-lighting-publication-receipt.json`.
Earth ruler observations recorded; source footprint expands rear clearance to
9.51 m and boundary length to 15.85 m, with side/front returns. Furniture and
house placements stay fixed. Lower direct light and softer fill are authored.

RX350 and final patio cleanup (2026-11-26): complete and published as Sites
version 11 under decision 0018. Separate white RX350 approximation with four
opening doors: 28 meshes, 10,340 triangles, 229,476 delivery bytes. The remaining
right-side stored set is removed: patio now 41 groups / 115 meshes / 64,600
triangles. All 460 retained patio accessors match exactly. Saved/reopened native
checks, 40 renderer-free web tests, 321 Python tests and static build pass.
21 anonymous hosted HTTP/hash checks pass (22,167,600 checked bytes). Receipt:
`build/sites/lexus-patio-publication-receipt.json`. No rendering or physical-phone
qualification is claimed. Subsequent release records on this page are historical.

Patio storage cleanup (2026-11-26): native/source and delivery changes done;
published as Sites version 10 under decision 0017. Two folding-chair stacks and folded
tables removed, including their colliders. All 42 retained asset groups have
exact predecessor attribute/index bytes and material records (468 accessors).
Two targeted renderer-free web tests, 321 Python tests and 20 anonymous HTTP/hash
checks pass. No rendering. Earlier version-9 release records below are historical.

Status values: `todo`, `in progress`, `done`, `blocked`. Update this file when a phase changes state.

**Latest release: Sites version 9, 2026-11-26.** Caillou photo patio integration
and publication are done under decision 0016: 45 authored groups, 4.34 MB delivery,
existing patio hinge binding, canopy mode visibility and 39 additional scoped
colliders. 39 renderer-free web tests, 321 Python tests and 20 fresh anonymous
HTTP/hash checks pass. No browser/render/stress or physical-phone tests were run.
The 22,164,740 bytes checked over HTTP describe delivered files, not measured
first-playable transfer or phone performance. See patio verification and
`build/sites/patio-publication-receipt.json`. Earlier release statuses below are
historical; full mobile qualification remains outstanding.

Photo patio/backyard follow-up (2026-11-26): **native candidate done**. All eight
supplied HEIC photos reviewed. Separate editable supplement and assembled house
candidate contain 45 asset groups / 75,688 triangles under decision 0015. Saved,
reopened, independent GLB, native hinge and layer-inclusion checks pass. User
authorized best-effort estimated dimensions. Rendered visual acceptance and web
integration remain unperformed; no publication or heavy renders. Production stays
intact. See [patio verification](patio-verification.md) for reproduction and limits.

Requirements, source inspection and the unchanged extraction/Blender baseline completed 2026-11-24. Decision [0003](decisions/0003-fidelity-mobile-public-delivery.md) governs fidelity, mobile delivery, and hosting; [0004](decisions/0004-deterministic-baseline-import.md) defines extraction/import. See the [initial inspection](inspection-2026-11-24.md) and [baseline verification results](baseline-verification.md).

| # | Phase | Status | Output | Notes |
|---|---|---|---|---|
| 0 | Repo skeleton, conventions, core helpers | done | this repo | Naming gaps fixed; numerical inventory/geometry/topology, organization, helper, door, material, registered-albedo, natural-detail and botanical validators added. 306 Python tests and 6 botanical GLB tests pass at this checkpoint. |
| 0a | Inspect source and settle delivery requirements | done | inspection report + decision 0003 | All three layouts reviewed in the in-app browser; phone viewport inspected. |
| 1 | Capture and extract original scene | done | `build/extract/` GLB, source manifest, original images and comparison views + scripts | 1,985 source nodes, 1,786 meshes, 114,533 triangles across all three layouts. Source hash unchanged. |
| 2 | Import, organize and prove fidelity in Blender | done | `source/blender/house.blend` + numerical/reopen/visual reports | All source nodes semantically organized; 15 room and 62 collision proxies; unchanged geometry/material data and all 57 matched views verified. See organized-scene verification. |
| 3 | Existing door rigs and animation | done | nine pivots/actions + door inventory | Nine existing swinging leaves, including French glass, independently animated and verified in saved Blender and exported GLB. Seven closed solid-backed panels stay static. Source-open pose is default. |
| 4 | High-detail materials | in progress | packed PBR materials + registered albedo and natural-detail masters | Completed source-faithful PBR/albedo stages; natural-surface candidate now locally validated on eight materials / 206 meshes. Original UV0, source layouts and registered patterns preserved. Broader visual polish remains. |
| 4a | Natural-surface detail follow-up | done | promoted `source/blender/house.blend` + 15 packed masters and delivery reports | Saved-state/palette/export and 13 local browser checks pass; 16 matched screenshots captured and eight pairs reviewed in-app. 200 appended vegetation UV1 maps, unchanged geometry, all three styles and door clips. Promoted and published as Sites version 3; fresh anonymous asset/control checks pass. |
| 5 | Finer object detail | in progress | completed botanical geometry, then existing fixtures/furniture | Authorized plant/tree replacements are accepted, promoted and published; further object refinement remains. Other geometry remains exact. |
| 5a | Botanical branches and leaves | done | promoted source and public Sites version 4 | 6,296 leaves across 96 authorized components; 1,690 other source meshes unchanged. 218,217 source triangles /218,993 with helpers. Native/export checks, 13 browser checks, eight visual comparison pairs and fresh anonymous hosted checks pass. |
| 6 | Lighting and cameras | in progress | persisted daylight recipe, World environment and web contact shading | Local daylight pass complete: calibrated existing lights, environment reflections, one shadow key and optional contact shading. Native/rendered source cameras and positions preserved; inherited style visibility corrected. Production renderer tuning and real-phone evaluation remain. See decision 0007. |
| 7 | Bake pipeline | in progress | bake scripts + `assets/textures/baked/` | Deterministic normal/ORM, registered albedo, licensed natural-surface masters, environment maps and delivery derivatives implemented. Optional lighting bakes/lightmaps still require validation in the production viewer. |
| 8 | Export and optimize | in progress | static viewer assets with phone/desktop tiers and manifests | Runtime batching and exact storage deduplication yield botanical phone 14,247,628 bytes / desktop 41,645,812 bytes without changing decoded export data. Production KTX2/meshopt, lazy style delivery and real-device budgets remain. Current assets include all three styles. |
| 9 | Phone-first web viewer | done | `web/` static three.js app | Compact touch/desktop controls, rooms, orbit/pinch, styles and doors implemented and browser-verified. Exact source/style/roof inventories, native material bindings and representative hosted touch controls pass. Physical-device qualification is tracked in phase 10. |
| 9a | Caillou's Plan presentation | done | published TV overlay + single-display configuration + chair placement manifest | Native/reopened/staging and 12 local checks/five screenshots pass. Caillou alone moves ten chair components and adds its footprint; console already centered. Original layouts/base assets stay intact. Version 6 public; 11 anonymous checks and public in-app review pass. Decision 0011. |
| 9b | Caillou furniture and bottles follow-up | done | published separate Blender supplements + presentation visibility/placement records | Native/reopened/staging, 14 local browser checks/seven screenshots and matched visual review pass: 15 translated source meshes, hidden ottoman/cup, five bottles. Base geometry/materials/colliders stay intact. 321 Python/37 web tests pass. Version 7 published; 13 anonymous hosted checks and public in-app review pass. Decision 0012. |
| 9c | Rendering clarity and opening depth follow-up | in progress | bounded higher-resolution renderer + verified image sidecar + scoped depth-order correction | Phone/desktop pixel budgets, contrast-aware FXAA, higher native color delivery and lossless native-sized bottle label. Preserve all version-7 content/placements and original layouts. Version 8 published; 19 anonymous HTTP delivery checks and matched desktop visual review pass. Full browser/phone qualification interrupted at user request after PC restarts. Decision 0013. |
| 9d | Caillou wooden exterior doors | in progress | separate six-part Blender supplement bound to three existing hinges | Replace only French entry pairs 131/132, 133/134 and patio leaf 178 with wooden rails/stiles and clear centers; laundry206 excluded. Native/reopened, independent glTF and staging checks pass: six meshes, three hinge groups, 1,302 triangles and 235,448-byte export. Version 8 published; native/staging/unit and partial in-app glass/hinge review pass, exact public asset delivery verified. Remaining integrated/phone qualification deferred to avoid intensive testing on this PC. Decision 0014. |
| 10 | Public hosting and release verification | in progress | public ChatGPT Sites URL + deployment checks | Combined clarity/exterior-door version 8 published; 19 fresh anonymous HTTP checks pass. Heavy runtime checks stopped per user after reported PC restarts. Real iPhone Safari/Android Chrome, mobile-network cold load and sustained performance remain release gates. |

The current release is version 8 with clarity, trim-depth and exterior-door updates.
Its delivery-only verification and incomplete runtime qualification are recorded in
[clarity verification](clarity-verification.md). Historical version-7 evidence follows.
The preceding viewer and its local static-build browser checks
passed. [Sites version 7 was published](https://home-walkthrough-dg-2026.mellybih.chatgpt.site/)
with the Caillou-only furniture/bottle revision under
[decision 0012](decisions/0012-caillou-furniture-and-bottles.md). Its local
native/browser/visual acceptance and all 13 fresh anonymous hosted checks pass;
the public seating corner was reviewed in-app. Version-6 evidence is historical.
The requested rendering-clarity/depth follow-up is now in progress; its new
candidate and acceptance are tracked in [clarity verification](clarity-verification.md).
The user's subsequent three-leaf exterior-door request is being authored as a
separate Caillou supplement for the same release; see
[exterior door verification](exterior-doors-verification.md).
Publication establishes a usable review link; it does not by itself
complete further visual polish, optimization or real-device release checks. See
[decision 0008](decisions/0008-phone-first-public-viewer.md) and the
[viewer verification record](viewer-verification.md) for implementation and test status.

The historical natural-surface update was published as version 3 with unchanged
source geometry. The later botanical stage intentionally replaces only authorized
plant/tree topology, retaining placements/envelopes and all layouts. Its corrected
candidate passed native/export/browser/visual checks, was promoted through a hash
guard and was published as version 4 with fresh anonymous verification. See
[botanical verification](botanical-verification.md).

## Answers to the original five questions

1. **Staging styles:** use a shared house asset plus one separately loaded asset per style, with a manifest for style-specific structure, materials, collisions, and visibility. Oxblood & Olive was the original default; Caillou's Plan uses original style 0 plus a separate TV overlay (decision 0011). The latest request temporarily exposes only Caillou via a reversible flag; original three arrangements and their numeric identities remain preserved in the project, with UI/URL/API selection restricted until the flag is cleared. Share/cache common resources rather than embedding duplicates everywhere; lazy style delivery remains outstanding.
2. **Real measurements:** the user explicitly confirmed: **treat the HTML as authoritative; real-world accuracy is unverified**. Preserve its geometry. Plans/photos are not a prerequisite and cannot silently override it.
3. **Hosting target:** **ChatGPT Sites**, as a static website publicly accessible to anyone with its link, including anonymous visitors without a ChatGPT account. Site access must be set to public and verified signed out. No user-specified size cap; use the mobile budgets below and verify platform limits during the hosting proof.
4. **Git remote:** **GitHub with Git LFS**, explicitly chosen by the user. No remote is configured yet. An exact repository/account and repository visibility are still setup details; the public viewer does not require public source code.
5. **Performance target:** **phones first**, specifically iPhone Safari and Android Chrome, with desktop support. Use adaptive delivery/rendering quality and real-device checks. Detailed masters are not a reason to force every phone to download/render the maximum quality tier.

## Fidelity acceptance gate

- Keep `reference/` untouched. It remains the scene/content authority after Blender takes over production authoring.
- Freeze a canonical procedural realization: source hash + seeded build-copy execution/captured data + fixed cameras. The original random textures and plant details otherwise change on reload. Record this limitation when comparing with a currently open live instance.
- Inventory and map all source objects and variants, including hidden groups, glass, small decor, exterior site content, doors, collision metadata, and animated fan parts. Include source-to-Blender-to-web identity mapping.
- Compare positions, rotations, dimensions, bounds and relevant silhouettes after coordinate conversion. Exact geometry/transforms are the baseline target; numerical/compression tolerances must be documented and measured, never used to permit layout edits.
- Compare matched views for every room, exterior, all three styles, and walk/dollhouse modes after import and each refinement stage. Visual and numerical checks are complementary.
- Permit surface/construction detail on existing objects, better PBR response and lighting. Do not add/remove objects, relocate them, resize furniture/rooms, invent openings/interiors, or redesign staging. Existing source differences between styles remain intentional.
- Original controls/layout may change. Correcting room-label metadata is allowed without changing geometry.
- Explicit later exceptions remain scoped: decision 0010 permits the accepted botanical topology changes; decision 0011 permits Caillou's enlarged TV frame/screen and its version-6 chair translation. Decision 0012 permits only Caillou's requested ottoman removal, revised chair/lamp/table positions, cup replacement and four hidden bottles; local/anonymous checks and version-7 publication pass. The console, base house assets and original styles remain unchanged.

## Provisional mobile budgets and release checks

These are engineering starting targets, not measured results or guarantees; revise from real-device evidence with an updated decision record.

- Aim for 60 fps where practical and sustained 30 fps or better during ordinary navigation on representative phones. Record actual device/browser versions, portrait/landscape, and sustained use results.
- Target at most **15 MB total cold transfer to the first playable view**, including code, decoders, environment, shared house, and initial style. Show a lightweight loading/poster view immediately; load other styles and high-quality assets later.
- Track visible triangle counts, draw calls, decoded/GPU texture memory, peak memory during a style switch, decode time and first-playable time independently. Smaller downloads alone do not establish mobile viability.
- Deliver KTX2 texture tiers derived from the masters, reuse textures/materials, limit device pixel ratio and costly effects, and dispose of unused resources safely. Lower tiers preserve scene inventory and placement.
- Test touch move/look together, tap selection versus dragging, orbit/pinch, portrait and landscape, safe areas, readable controls, at least 44 CSS px touch targets, loading/error states, background/resume and WebGL context loss. Do not depend on hover, a keyboard, or pointer lock on phones.
- Verify on real iPhone Safari and Android Chrome plus desktop browsers. Desktop viewport emulation validates layout only. Check the published URL while signed out and on a phone/mobile connection; test every style and door interaction.

## Remaining setup and implementation prerequisites

- Select/create the exact GitHub repository and configure its remote. Repository visibility and Git LFS capacity must be checked when provisioning; no repo or remote has been created by this inspection.
- Sites version 7 is published and anonymously verified. See `build/sites/caillou-furniture-publication-receipt.json`, `build/verify/caillou-furniture-hosted.json` and `caillou-verification.md`. Version-6 and earlier release evidence remains historical in that document, `viewer-verification.md`, `detail-verification.md` and `botanical-verification.md`. Mobile-network cache behavior and real-device performance remain to be measured.
- Blender 5.3.0 is installed but not on PATH. Future scripts should accept/discover a local executable path, not hard-code a Windows path into portable pipeline logic. Desktop Blender avoids requiring the optional `bpy` wheel locally.
- Semantic authoring names, source identity mapping, room/collision helpers and supported door rigs are complete. Retain their contracts during detailing/export; do not reconstruct over authored improvements.
- Runtime metadata for styles, lights/fans, roof visibility, labels, collisions and cameras is captured. The production viewer implements navigation, rooms, style/roof visibility, lighting and supported doors. Optional glTF-compatible lightmap baking and further rendering refinement remain.

## Completed baseline evidence (historical stage)

- Numerical import and reopened-file validation: all 1,985 nodes and 1,786 meshes retained, 114,533 triangles with matching connectivity/winding, maximum bounds error about 0.0102 mm against a 0.1 mm conversion tolerance.
- All 97 original canvas PNGs packed into `house.blend`, with matching hashes and dimensions after reopening.
- 57 fixed-camera comparisons (19 cameras x 3 layouts), all visible inventories pass. No flagged appearance differences; worst view has 0.0532% of pixels differing by more than 8/255 in any RGB channel.
- Browser comparison uses source lighting and restores glTF-unsupported bump/shadow metadata; it is not a claim of identical native Blender lighting or phone performance. Live in-app original layouts also checked visually.
- 83 Python tests and 2 extraction tests pass. The original `reference/` is unchanged. Commands and artifacts are documented in `README.md` and `docs/baseline-verification.md`.

## Completed organization and door evidence (historical stage)

- All 1,985 source nodes mapped to semantic names and nested collections, with original source IDs retained. Source mesh/UV/material data fingerprints unchanged, including after reopening.
- 15 room footprints, 62 collision proxies, 15 room cameras and original spawn are hidden from the viewer. Active source colliders match 51/52/51 across the three layouts.
- Nine independent one-second door clips; eleven existing mesh components checked closed/midpoint/open, with no movement of unrelated objects. Seven closed solid-backed panels remain static.
- Reopened geometry and all 97 packed-image hashes pass. All 57 matched views pass with zero flags or browser errors; worst pixel fraction above 8/255 is 0.05034%. Live original and matched layouts checked again in the in-app browser.
- Exported door endpoints, independent playback, helper states and UI close/open/reset all pass. 111 Python tests and two extraction tests pass.
- Details, reproduction commands and scope: [organized-scene verification](organized-scene-verification.md), [decision 0005](decisions/0005-organized-source-helpers-and-door-rigs.md), and `README.md`.

## Completed first material-pass evidence (historical stage)

- This stage added 131 upgraded materials on 1,090 existing
  meshes, with 18 packed 2K normal/ORM masters. Original albedo, UVs, assignments,
  geometry, all three layouts, helpers and door rigs remain verified unchanged.
- All 93 matched material views and 122 map-alpha checks per delivery tier pass;
  all 131 upgraded shaders compile, with zero browser/shader errors. Nine doors
  pass endpoint, isolation and UI playback checks against the actual phone GLB.
- Phone export: 13,955,672 bytes, 81.25 MiB estimated imported texture storage
  including mipmaps. Desktop export: 31,071,572 bytes, 176.25 MiB. Draw calls remain
  high (802–864 in the dollhouse main pass); these are asset measurements, not
  first-playable website totals or real-phone performance results.
- 146 Python tests, five Node tests and 12 Blender image-conversion/cache sentinel
  checks pass. The previous source is backed up under `build/materials/`.
- Later albedo, lighting and production-viewer work is recorded below and in
  [viewer verification](viewer-verification.md). See [material verification](material-verification.md)
  and [decision 0006](decisions/0006-source-faithful-pbr-material-pass.md) for this stage's evidence.

## Completed registered albedo and daylight pass (historical stage)

- 52 registered 2K color masters refine 88 materials / 456 existing meshes, with
  protected original patterns, palette, edges and exact alpha. The earlier shared
  normal/ORM maps and all original source content remain verified.
- Calibrated existing lights, corrected native sun orientation, true-linear
  floating EXR World and matching web HDR are persisted. The local renderer adds
  one shadow key and optional half-resolution contact shading.
- A native render exposed and led to repair of parent-only style exclusions.
  The saved Blender layers now contain exactly 882 / 914 / 852 source meshes;
  actual membership, not just exclusion flags, is checked.
- Reopened source validation passes with zero errors, including all 52 pixel
  audits, the original geometry/material contract, helpers, door rigs and linear
  environment samples. Native Cycles proof and all 93 browser views pass; all
  nine exported doors work; zero browser errors. 193 Python and eight Node tests pass.
- Phone GLB: 14,667,108 bytes / 99.75 MiB estimated imported textures. Desktop:
  33,189,864 bytes / 312.75 MiB. The HDR adds 222,185 bytes. These are asset costs,
  not full website transfer or measured real-phone memory/FPS. Those comparison
  renders preceded the production viewer's runtime batching.
- Verified source promoted with hash guards; previous first-pass source retained
  under `build/refinement/previous-house.blend`. `npm run export:refined`
  reproduces this stage. See [refinement verification](refinement-verification.md)
  and [decision 0007](decisions/0007-registered-albedo-and-daylight.md).

## Completed natural-surface detail publication

- Eight materials on 206 existing meshes receive opaque leaf/bark/grass PBR
  detail and source-registered oak/masonry/deck relief, using 15 packed masters.
  Licensed source imagery is documented alongside the assets. The natural color
  masters keep opaque alpha and source mean linear colors within 0.000304 per
  channel, below the 0.002 acceptance limit.
- Exactly 200 vegetation meshes gain a second UV map for consistent physical
  scale. UV0, positions, normals, indices, topology, material slots, all three
  layouts and all nine door clips are unchanged. Existing objects retain their
  silhouettes and positions; this does not complete the finer-object-detail phase.
- Reopened Blender validation, the immutable predecessor contract, palette
  checks and independent GLB comparisons pass. Both tiers preserve 1,786 source
  meshes / 114,533 triangles, 5,512 original attribute arrays and nine animation
  tracks exactly. Additional UV1 affine error is at most 0.000000835.
- Exact binary-storage deduplication preserves every decoded component and
  encoded image. Optimized phone delivery is 11,600,180 bytes; desktop delivery
  is 40,217,000 bytes. These asset measurements do not establish total website
  transfer, actual mobile GPU memory or sustained phone performance.
- Verified candidate and promoted production SHA-256:
  `4fb2c4cf65f62db9c126fbaa763ecddc9a1f162f432d4bf7a7e56c49e3b2df11`.
  This historical stage uses `export:detail` with its explicit saved input;
  current production uses `npm run export:botanical`. The historical promotion
  receipt is `build/detail/promotion-receipt.json`; the previous source is retained
  at `build/detail/previous-house.ddc9c51e9a7547e4574fd115eafd0dee9faf8ce3eeca7256d79275649eb297b2.blend`.
- The production viewer passes 13 local browser checks and captures 16 matched
  screenshots with zero browser errors, using the phone tier on desktop and an
  emulated phone. Eight matched original/detail pairs were reviewed in the in-app
  browser. Sites version 3 deployment succeeded at the same public URL; the
  receipt is `build/sites/detail-publication-receipt.json`. A fresh anonymous
  session received the exact new GLB, HDR and bundle with HTTP 200 and matching
  hashes; source inventory, styles/modes and simultaneous touch/cancel checks pass
  with zero browser errors. Evidence is `build/verify/public-viewer-hosted.json`.
  The ready public viewer was also inspected in-app. Real iPhone/Android checks
  remain open; the anonymous phone-sized session was desktop emulation.
- Historical stage tests: 258 Python tests, including strict detail-state, palette,
  restoration and promotion guards; Node checks also cover exact geometry/UV0
  preservation and lossless delivery optimization. See
  [detail verification](detail-verification.md) and
  [decision 0009](decisions/0009-natural-surface-detail.md).

## Completed botanical release evidence

- Production SHA256 `3f6f8f43280ed83db627ab1504c4d1e6f838756828565292fb80560cdaa52be1` contains 6,296 leaves across five tree canopies and 81 indoor foliage components, plus connected branches on ten existing trunks/stems. No source objects or plants are added. Original meshes remain retained for provenance.
- Reopened validation reports no expected-state, predecessor-projection or restoration differences. Both-tier export checks preserve the 1,690 untouched source meshes, original trunk prefixes, protected materials and all nine clips. Whole-plant extents are 99.3453–99.9330% of the originals with zero expansion. All three style inventories remain exact.
- Exact storage optimization produces phone 14,247,628-byte and desktop 41,645,812-byte GLBs. The viewer uses the phone tier on both screen sizes. The final candidate passes 13 browser checks with 16 screenshots; all eight matched original/new pairs and the live plant were accepted in-app.
- Imported material textures estimate 90.416 MiB across 113 upload groups, excluding environment, geometry, render targets and drivers. Local phone living/tree-detail main draw samples are 46/123, plus two fullscreen passes; these are not sustained FPS measurements.
- Fresh local-preview Performance entries recorded 14,604,784 encoded body bytes and 14,606,884 response-transfer bytes before loading comparisons, within the provisional 15 MB target. This includes observed code/metadata/model/HDR responses but excludes request/TLS overhead and unlisted worker-internal resources; it is not a public-CDN or real-phone measurement.
- Promotion retained the hashed preceding `4fb2c4cf...` source. Sites version 4 published successfully; fresh anonymous hosted checks pass HTTP 200 and exact bundle/GLB/HDR hashes, inventory, styles/modes and simultaneous touch/cancel with zero browser errors. The public tree and plant were inspected in-app. Receipts and test scope are in [botanical verification](botanical-verification.md); physical-device qualification remains open.

### 2026-11-26 imported car and selected-area surroundings

Native source, compression and context export complete under decision 0022. Context is 720 triangles / 71,708 bytes / seven draws, without textures or shadow casters. Integrated build and 321 Python tests pass; publication pending. Physical-phone qualification remains deferred.


Published as Sites version 14 at https://home-walkthrough-dg-2026.mellybih.chatgpt.site, source commit `21c09fbe8f1d74364bbf51b06984476bb6cf9d7c`. Receipt: `build/sites/lexus-context-publication-receipt.json`. Fresh anonymous sequential HTTP verification passes 22 exact-file checks, including both new assets, metadata, notices and viewer bundle (`build/verify/lexus-context-hosted-delivery.json`). Tests: 321 Python, 50 existing web/control tests, plus the new context integration test. No full-scene rendering, stress or physical-phone qualification was performed.


2026-11-26 correction published as Sites version 15, commit `96c7b3aea913654524bc17d53a331a6d87c959ad`. Decision 0023 corrects dielectric car/glass materials and replaces the inferred rear structure with recessed drainage terrain and a grated concrete inlet. Original patio shed remains. Receipt `build/sites/glass-drainage-publication-receipt.json`; fresh anonymous HTTP verification passes 22 checks (`build/verify/glass-drainage-hosted-delivery.json`). 321 Python and two targeted loaded-asset tests pass. No full rendering/physical-phone qualification.

### Bailey v1-v3

Three Pinterest-led native mockups built under decision 0024; normal TV retained. Version/material switching and shared outdoor integration pass, including exact material-instance restoration for Caillou. 52 web tests and 321 Python tests pass. Native/reopened exports and lightweight layout-footprint review complete; publication pending. No full-house render or phone acceptance claimed.


Published 2026-11-26 as Sites version 16, source commit `fd1e58235204c8d842db96195cc413528c2bbcc1`, at https://home-walkthrough-dg-2026.mellybih.chatgpt.site. Receipt: `build/sites/bailey-publication-receipt.json`. Fresh anonymous sequential HTTP verification passes 25 exact-file checks (`build/verify/bailey-hosted-delivery.json`). This includes all three Bailey assets, corrected vehicle and drainage context, metadata, notices and current viewer bundle.


`nExpanded roads/field lighting, raised driver view, collapsible HUD and v3 coffee-table clearance: published as Sites v25 under decision 0033. 59 web/321 Python/54 route checks and 25 hosted delivery checks pass. Physical-device qualification outstanding.

Nearby vehicle exits, dual-street driveway and detailed context trees: published Sites v26 under decision 0034; 60 web/321 Python and 25 delivery checks pass. Real-device performance remains unqualified.

- Captain Toad and fuller foliage (decision 0035): native character/animations, four collision-checked circuits, opening/closing doors, banish persistence and articulated cartoon car impacts implemented; 65 web / 321 Python tests pass. Focused one-frame review accepted; Sites v27 published with 26 anonymous exact-file HTTP checks passing. Physical-phone/performance qualification remains outstanding.

- Toad sound/outdoor-start follow-up: implemented original synthesized cues, persisted mute, open approach from car spawn, extended outdoor route, and closed exterior-door defaults. Nearby summon and in-car layout switching also completed. Tests: 70 web / 321 Python. Published Sites v28 with 26 exact anonymous HTTP checks.

- Default landing presentation follow-up: user selected Bailey v3 (superseding initial v1 request), with night mode. Explicit shared `style` and `time=day` URL overrides are retained. Published Sites v29; 70 web / 321 Python tests and 26 exact anonymous HTTP checks pass.

- Toad pacing follow-up: faster walking/running, smooth speed transitions, brief occasional pauses and launch-recovery catch-up implemented. 72 web / 321 Python tests pass; Sites v30 published with 26 exact anonymous HTTP checks passing.


- Fast carjack / night polish (decision 0036): implemented recovery sprint, safe player exit, brief collision-aware joyride, park/exit and resumed normal route. Added native flush porch/carport lighting, balanced indoor night fill, and supported fruit-plate placements in all Bailey layouts. Focused single-frame review completed with zero browser errors after correcting the scoped vertical placement contract; carjack phases idle/chase/ride/exit completed, player walking restored and NPC resumed walking with blockedTime=0. Published Sites v31 (commit 4ebfc16281503a7058ccbf7abeeb6fdb2a2543df). 77 web / 321 Python checks pass; 26 anonymous exact-file HTTP checks pass. Receipts: build/sites/toad-carjack-publication-receipt.json and build/verify/toad-carjack-hosted.json. Physical-phone/performance qualification remains outstanding.


GitHub handoff verification: isolated clean-folder restoration rebuilt all 27 static output files byte-for-byte identical to the handoff bundle. Installed lockfile dependencies were reused; no existing build inputs were reused. Executable bundle and scene assets match Sites v31; duplicate license-credit lines were cleaned up and staging is now idempotent. Evidence: `handoff/release-evidence/clean-build.json`.
