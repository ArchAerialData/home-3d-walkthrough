# AGENTS.md

Read this file first. It is the complete handoff for any agent (Claude, Codex, Copilot, Cursor, etc.) working on this repo on any machine. Do not assume you have any chat history: if something is not written in this repo, it has not been decided.

## 0. Current handoff � read before historical checkpoints

The complete project is now prepared for GitHub at
`https://github.com/ArchAerialData/home-3d-walkthrough` (public, explicitly requested).
**Read `docs/HANDOFF.md` for the current state and clean-clone setup.**
Sites v31 is current: all four presentations are available, Bailey v3/night is the
default, the imported 2012 Lexus replaces the old approximation, and Captain Toad
includes the short carjack prank. Later decisions 0015�0036 supersede conflicting
older Caillou-only/layout statements below within their authorized scope.

`web/public/assets/` is a tracked ready-to-run release snapshot. Generated `build/`
remains ignored. `handoff/pipeline-cache/` is an explicit, byte-exact LFS snapshot
of the 53 inputs needed to reproduce current asset staging; restore missing inputs
with `npm run handoff:restore`. Do not restore this baseline over newer local exports.
`CLAUDE.md` is the Claude entry point. No GitHub push-to-Sites deployment is configured.

## 1. What this project is

A residential home 3D walkthrough, being rebuilt from a single procedural three.js HTML page into a proper asset pipeline:

```
Blender (.blend, production source)  ->  bake textures  ->  glTF 2.0 (.glb)  ->  optimize  ->  three.js web viewer (static hosting)
```

Goals, in priority order:

1. Preserve the original scene's layout, dimensions, object inventory, placement, silhouettes, and all three staging variants. Improve fidelity without adding, removing, or relocating scene content.
2. Publish an interactive website through ChatGPT Sites, publicly accessible to anyone with its link without an account. Keep the viewer static and portable.
3. Make phones the primary target (iPhone Safari and Android Chrome), with desktop support too.
4. Higher visual quality: high-resolution PBR materials, finer surface/object detail, and better lighting, within mobile performance budgets.
5. Interactivity: animated existing doors where supported by the source geometry, walk mode, dollhouse/orbit mode, room labels, and staging-style switching. The original control layout may be redesigned.
6. A reproducible, scripted pipeline so any change made in Blender can be re-exported to the web build with one command.

The original page is preserved read-only at `reference/original-walkthrough/index.html`. It remains the fidelity reference for geometry, room layout, objects, finishes, and style differences even after Blender becomes the editable production source. Its accuracy to the real house is unverified; the user explicitly chose the HTML as authoritative. The original UI is a behavior reference, not a required design. See `docs/source-scene-notes.md` and `docs/decisions/0003-fidelity-mobile-public-delivery.md`.

## 2. Repo map

| Path | Purpose | Tracked in git |
|---|---|---|
| `AGENTS.md` | This handoff file. Keep it current. | yes |
| `README.md` | Human-facing overview and quick start. | yes |
| `docs/architecture.md` | Pipeline stages, file formats, and why. | yes |
| `docs/conventions.md` | Units, axes, naming, collections, materials, animation rules. **Binding.** | yes |
| `docs/source-scene-notes.md` | Facts extracted from the original HTML (rooms, doors, styles, controls). | yes |
| `docs/roadmap.md` | Phased plan with status. Update when you finish or start a phase. | yes |
| `docs/inspection-2026-11-24.md` | Initial source/repo audit, validation evidence, and implementation prerequisites. | yes |
| `docs/organized-scene-verification.md` | Saved organized scene, hidden helpers, door rigs and parity evidence. | yes |
| `docs/material-verification.md` | First PBR pass, preserved source data, delivery texture costs and verification limits. | yes |
| `docs/refinement-verification.md` | Registered albedo, daylight, native visibility correction and delivery evidence. | yes |
| `docs/viewer-verification.md` | Production viewer, browser/device checks and public deployment evidence. | yes |
| `docs/detail-verification.md` | Natural surface detail, immutable scene proof, exact delivery optimization and public update evidence. | yes |
| `docs/botanical-verification.md` | Authorized plant topology replacement, preserved placements/envelopes, candidate identities and native/export/browser acceptance status. | yes |
| `docs/caillou-verification.md` | Separate oversized-TV presentation, unchanged base hashes, camera fit and release evidence. | yes |
| `docs/clarity-verification.md` | Render resolution, higher-detail image delivery, coplanar-surface correction and release evidence. | yes |
| `docs/exterior-doors-verification.md` | Caillou-only wooden exterior leaf overlays, existing hinge bindings and release evidence. | yes |
| `docs/baseline-verification.md` | Verified extraction/import counts, comparison evidence, scope and remaining work. | yes |
| `docs/decisions/` | Architecture decision records (ADRs). Add one for any non-trivial decision. | yes |
| `config/` | Deterministic extraction/capture settings and calibrated daylight recipe. | yes |
| `package.json`, `package-lock.json` | Pinned Node extraction/verification dependencies and commands. | yes |
| `reference/original-walkthrough/` | Untouched copy of the original HTML. **Never edit.** | yes |
| `core/walkthrough/` | Shared Python package: units, axis transforms, naming rules. Pure Python, no `bpy`, so it is unit-testable. | yes |
| `scripts/blender/` | Scripts that run inside Blender (`bpy`). | yes |
| `scripts/build/` | Scripts that run outside Blender (export, optimize, validate). | yes |
| `source/blender/` | `.blend` source files. | yes, via Git LFS |
| `assets/textures/source/` | Hand-authored or downloaded texture sources (with license info). | yes, via Git LFS |
| `assets/textures/baked/` | Baked texture maps produced by the pipeline. | yes, via Git LFS |
| `assets/hdri/` | Environment HDRIs (with license info). | yes, via Git LFS |
| `web/` | Phone-first production three.js viewer and static build. | yes |
| `build/` | All generated output (intermediate and final `.glb`, logs). Reproducible, so ignored. | **no** |
| `tests/` | pytest tests for `core/` and build scripts. | yes |

## 3. Toolchain (pinned)

| Tool | Version | Notes |
|---|---|---|
| Blender | **5.3** | Desktop executable verified as 5.3.0 on 2026-11-24. `.blend` files must be saved with 5.3. Do not save with a newer Blender without updating this table and `requirements-blender.txt`. |
| Python | 3.11+ for `core/` and tests; **3.13 exactly** if you also install `bpy` (the 5.3.0 wheel requires `==3.13.*`). Use 3.13 everywhere to keep one venv. | |
| `bpy` (pip) | **5.3.0** | Headless Blender, used by cloud/CI agents that cannot run the desktop app. Must match the Blender version. |
| Node.js | **22.12+** for `web/`; 20+ for the original pipeline | The production package sets its own supported runtime minimum. |
| three.js (extraction/comparison) | **0.128.0** | Matches the original and remains isolated in the root package. |
| three.js (production viewer) | **0.187.0** | Pinned separately in `web/package.json` and its lockfile. |
| Vite (production viewer) | **8.3.8** | Static build tooling in `web/`; output needs no application server. |
| Playwright | **1.65.1** | Reproducible Chromium extraction and local asset verification; installed from the lockfile. |
| Git LFS | any | Required. Binary assets must not go into plain git. |

## 4. Rules for agents

- **Binding conventions are in `docs/conventions.md`.** Units, axes, and object naming are load-bearing for the web viewer. Do not deviate silently.
- **Never edit `reference/`.** It is the provenance record.
- **Blender is the editable production source** for geometry, materials, and animation. The original HTML remains the fidelity authority. Do not hand-edit `.glb` files; change the `.blend` or the scripts and re-export.
- **Fidelity before detail:** validate an unchanged import against a deterministic source inventory and matched views before upgrading it. Preserve all three original layouts, including style-dependent walls and collisions. Do not invent door leaves, closet interiors, landscaping, furniture, or decor. Hidden variants and small objects still count.
- **Authorized botanical topology refinement:** the later user request explicitly replaces blob foliage with actual leaves/branches. Decision 0010 permits changes to the 86 original foliage meshes and ten associated trunks, while preserving object IDs/transforms, pots, plant envelopes and all staging membership. Other 1,690 source meshes remain exact. Do not use the older no-topology rule to retain the rejected blobs.
- **Authorized Caillou presentation:** decision 0011 permits Caillou's Plan, based on original style 0. Its TV frame `source.mesh.000531` and screen `source.mesh.000532` are visually replaced by a separate oversized-TV overlay with GTA VI artwork. Version 6 moved green armchair group `source.group.000503` (ten meshes `.000504`–`.000513`) three feet backward toward the window through a saved Blender placement manifest and added a Caillou-only geometry-derived collider. The console is already centered and stays unchanged. Preserve the production house/base GLB and all three original styles. The public viewer temporarily exposes only Caillou: `presentations.singleDisplay=true` hides layout choices and routes URL/API selections to it. Clearing that flag restores original `0`/`1`/`2` choices, transforms and collision lists. This exception does not authorize changes to original layouts.
- **Authorized Caillou furniture and bottles follow-up:** decision 0012 records the later request to remove the green round ottoman from Caillou, shift its chair/floor lamp/round table left toward the sofa, replace the cup with a Smirnoff Ice bottle and add a few hidden bottles. This supersedes the prior Caillou chair position only; it does not change the original styles or base assets. Separate Blender supplements bind 15 translated source meshes, hidden ottoman/cup IDs and five bottles (one replacement plus four additions); native/reopened/staging and 14 local browser checks pass, with matched visual review accepted. Sites version 7 is published, with 13 anonymous hosted checks and public in-app review passing. Exact identities, positions and collision scope are in `docs/caillou-verification.md`. Do not infer additional furniture removal or movement from this exception.
- **Visual verification:** compare the original in the in-app browser with the new viewer at matched cameras after import and each refinement stage. Use numerical transform/dimension checks as well; screenshots alone do not establish exact geometry parity.
- **Rendering clarity follow-up:** decision 0013 records the request for higher resolution on phones/desktops and an opening depth-order fix. Preserve version-7 geometry/placements and the production house/base GLB. Higher-detail sidecar images must come from verified native exports with original bindings; the bottle label stays native-sized and changes to lossless delivery. A depth bias is allowed only on numerically verified coplanar reveal/trim surfaces. Version 8 is published with exact anonymous HTTP delivery checks; the interrupted full browser/phone qualification remains incomplete in `docs/clarity-verification.md`.
- **Authorized Caillou exterior doors:** decision 0014 permits separate wooden rails/stiles and clear centers on exactly three existing exterior leaves: French entry source pairs `.000131`/`.000132` and `.000133`/`.000134`, plus patio leaf `.000178`. Internal laundry `.000206` remains unchanged. The six-part supplement binds existing `door.entry.1`, `door.entry.2` and `door.dining.1` hinges at the original open pose, preserving openings, original clips, collision positions and all original layouts/base assets. Native/reopened, independent glTF and staging checks pass for six meshes, three groups and 1,302 triangles. Version 8 is published with exact HTTP asset verification; remaining runtime/phone qualification is deferred under the latest execution constraint in `docs/exterior-doors-verification.md`.
- **Mobile is a release requirement:** optimize texture memory, draw calls, geometry, and loading without removing source content. Real-device Safari/Chrome checks are required; a narrow desktop viewport is only a layout check.
- **Everything in `build/` must be reproducible** from tracked files plus the commands in `README.md`.
- **Web compatibility is a hard constraint.** Anything that does not survive glTF export (procedural shader nodes, modifiers that are not applied, drivers, constraints, Geometry Nodes that are not realized) must be baked, applied, or replaced before export. See `docs/architecture.md` section "What survives export".
- **Keep pure logic in `core/`** (no `bpy` import) so it can be tested without Blender. Blender-specific glue goes in `scripts/blender/`.
- **Small, verifiable changes.** Run `python -m pytest` before committing. If you add a pipeline stage, add a test or a validation check for its output.
- **Record decisions.** Any choice that a later agent might otherwise reverse goes in `docs/decisions/NNNN-title.md`.
- **Update `docs/roadmap.md`** status when you start or finish a phase, and update this file if the repo map or toolchain changes.
- **Paths:** the user's working copy is on Windows (`A:\_VS-Code Repos\home-3d-walkthrough`). Cloud agents run on Linux. Use `pathlib` and repo-relative paths, never hard-coded absolute paths.
- **Licensing:** any third-party texture, HDRI, or model must have its license recorded next to it (a `LICENSE.txt` or `SOURCE.md` in the same folder). Prefer CC0 sources.

## 5. Current state

**Latest release: Sites version 16 (2026-11-26).** Decision 0024 adds Bailey v1
(Walnut & Olive), Bailey v2 (Burgundy & Blue), Bailey v3 (Oak & Sea Glass), with
original authored furniture, packed finish maps and native material/collider
manifests in `source/blender/bailey_v1.blend` through `bailey_v3.blend`. Rebuild with
`npm run caillou:bailey`, then `npm run web:build`. Normal TV source pair
`.000531`/`.000532` remains visible for Bailey. Caillou remains default and restores
exact original material instances; its TV, furniture and bottles are unchanged.
The four named versions are exposed; original three layouts are retained but
hidden from the menu. Exterior supplements are shared once via visibleVariantIds.
Only declared furniture colliders may be removed; structural collisions remain.

Version 15 car dielectric/transparent-glass/cabin and rear drainage corrections
remain included under decision 0023. The inferred rear structure is gone; the
actual patio shed remains. The context replaces only the ground plane for its
recessed channel and reuses original grass material without extra images. Keep
all native source/image/geometry changes reproducible, never modify the base
house or historical Caillou sources to edit Bailey.

52 web tests and 321 Python tests pass; native save/reopen/export, actual GLTF
loading/material/visibility and footprint review pass. No heavy/full-house render
or real-phone acceptance claimed. Source commit
`fd1e58235204c8d842db96195cc413528c2bbcc1`; receipt
`build/sites/bailey-publication-receipt.json`; 25 anonymous exact-delivery checks in
`build/verify/bailey-hosted-delivery.json`. See `docs/bailey-verification.md`.



2026-11-26 correction published as Sites version 15, commit `96c7b3aea913654524bc17d53a331a6d87c959ad`. Decision 0023 corrects dielectric car/glass materials and replaces the inferred rear structure with recessed drainage terrain and a grated concrete inlet. Original patio shed remains. Receipt `build/sites/glass-drainage-publication-receipt.json`; fresh anonymous HTTP verification passes 22 checks (`build/verify/glass-drainage-hosted-delivery.json`). 321 Python and two targeted loaded-asset tests pass. No full rendering/physical-phone qualification.


**Latest release (2026-11-26): Sites version 14**, superseding all historical release numbers below. Decision 0022 adds the user-supplied detailed 2012 Lexus (106 retained meshes, 510,619 triangles, four independent opening doors, driver left; stray wheel excluded) and an estimated low-poly neighborhood supplement from the selected Earth area. Native placed source: `source/blender/caillou-lexus-2012.blend`; original rig preserved. Native Meshopt delivery is 12,386,608 bytes with exact decoded mesh attributes/connectivity and tightly bounded rotation-key encoding. Context: `source/blender/neighborhood-context.blend`, 720 triangles, seven batches, 71,708 bytes, no textures/lights/shadow casting. Commands: `npm run caillou:lexus`, `npm run caillou:context`, `npm run web:build`. Base house and patio unchanged. 321 Python tests, 50 prior web tests plus new context test pass. Public 22 exact HTTP checks pass; receipt `build/sites/lexus-context-publication-receipt.json`, delivery report `build/verify/lexus-context-hosted-delivery.json`, commit `21c09fbe8f1d74364bbf51b06984476bb6cf9d7c`. Keep low-load constraint; phone/visual qualification remains outstanding. Do not rebuild the old procedural car for current delivery.


**Local imported-car candidate (2026-11-26):** user supplied a detailed 2012 RX350
from Sketchfab; provenance/license is in `assets/models/source/lexus-2012/SOURCE.md`.
`source/blender/lexus-2012-rigged.blend` has four independently opening existing
door assemblies. All imported mesh/UV/normal/material data preserved exactly;
closed-pose transforms unchanged. Extra tire/rim `wheel.032`/`.033` are hidden
recoverably and omitted from export. 106 meshes / 510,619 triangles / 25,412,816
bytes. Native/reopen and renderer-free glTF animation checks pass. See
`docs/imported-lexus-verification.md`; reproduce with
`python scripts/build/imported_lexus_rig.py`. This is a separate local asset,
not the public driveway supplement. Sites version 13 remains unchanged.

**Latest release: Sites version 13, November 26, 2026 (America/Chicago).**
Decisions 0020/0021 move the shed 0.66 m toward the wooden side fence, remove
chain-link and add a clear 0.84 m concrete left walkway. All 41 other patio
groups remain exact. Patio: 43 groups / 117 meshes / 64,264 triangles / 36
colliders / 4,131,448 bytes. RX350 revision 2 replaces the rejected crude body
with shaped panels, actual wheel openings, detailed wheels/lights/grille/cabin
and physically correct US-left steering and door labels. Four doors remain
interactive: 20 native painted-panel/body/wheel clearance checks pass. Car:
32 meshes / 23,172 triangles / 511,048 bytes. Source remains
`source/blender/caillou-lexus.blend`, geometry builder now also uses
`scripts/blender/lexus_detail.py`. Original house, yard boundary, lighting and
car placement remain unchanged. Native/reopen, independent GLB, 41 renderer-free
web tests, 321 Python tests and 21 anonymous hosted hash checks pass. A small CPU
car shape diagram was inspected; browser/PBR/phone qualification remains open.
See `docs/shed-car-revision-verification.md` and
`build/sites/shed-car-publication-receipt.json`, source commit
`05525a8c852bd54a34e5a88513cc2d4bbfa6feec`. Prior releases below are historical.

**Historical release: Sites version 12, November 26, 2026 (America/Chicago).**
Decision 0019 authorizes satellite-informed backyard/fence expansion and softer
daylight. In-app Earth ruler estimates: rear clearance 9.51 m, rear boundary
15.85 m, long side return 28.54 m. Not surveyed parcel boundaries. Existing
rear/end fences expand; side/front returns added. Native supplement and assembled
candidate contain 43 groups / 65,128 triangles; delivery 117 meshes, 37 patio
colliders, 4,149,396 bytes. All 39 non-fence groups, house and car stay unchanged.
Recipes: `config/backyard-footprint.json`, `config/soft-daylight.json`, embedded
in the saved source. Reproduce via `python scripts/build/patio_photo.py`,
`npm run patio:export`, `npm run web:build`. Native/reopen, independent GLB,
452 exact retained accessors, 41 renderer-free web tests, 321 Python tests and
21 anonymous hosted hash checks pass. No rendering/physical-phone qualification.
See `docs/yard-lighting-verification.md`; receipt
`build/sites/yard-lighting-publication-receipt.json`, source commit
`347c84d95c41b81837ac036efebd00787dc44fe6`. Earlier releases below are historical.

**Historical release: Sites version 11, 2026-11-26.** Decision 0018 adds the approved
lightweight white 2021 RX350 approximation, street-facing in the driveway, with
four independent opening side doors. Editable source:
`source/blender/caillou-lexus.blend`; reproduce with `npm run caillou:lexus`,
then `npm run web:build`. The 28-mesh/10,340-triangle supplement is 229,476 bytes,
Caillou-only, starts closed and uses the existing door action UI. The final
right-side stored patio set (`site.patio.folded_recliners`) is also removed,
superseding decision 0017's retention. Patio now has 41 groups / 115 delivery
meshes / 64,600 triangles / 35 colliders / 4,109,396 bytes. The car adds one body
collider and four moving door segments. Base house/source remains unchanged.
40 renderer-free web tests, 321 Python tests, native save/reopen, exact patio
retention and 21 anonymous hosted asset/hash checks pass. No rendering, browser
or physical-phone qualification is claimed. See `docs/lexus-verification.md`
and `build/sites/lexus-patio-publication-receipt.json`. Source commit:
`9e079b6baec164a79c2c662a80f56ff260b97d0d`. All release records below are historical.

**Historical release: Sites version 10, 2026-11-26.** Decision 0017 removes exactly
the two folding-chair stacks beside the patio door and the folded tables leaning
against the lounge. Native patio and assembled candidate updated; 42 asset groups,
117 delivery meshes, 64,960 triangles, 36 colliders, 4,121,760-byte patio GLB.
All retained geometry/material data remain exact against version 9. Native/reopen,
independent GLB, two targeted renderer-free web tests, 321 Python tests and
20 anonymous hosted HTTP/hash checks pass. Receipt:
`build/sites/patio-storage-removal-publication-receipt.json`, commit
`de5efdb4cedc1f839f90070ab373892d974fe8e2`. Prior version-9 records below are
historical. No heavy rendering/browser/stress tests were run.

**Photo patio follow-up (2026-11-26):** decision 0015 authorizes a photo-led
outdoor candidate from all eight `reference/patio-reference-add-on/` photos.
The user accepts best-effort dimensions. This scoped exception allows the visible
patio/backyard assets absent from the HTML. Keep production sources intact; use a
separate supplement and assembled candidate, with estimated dimensions labeled.
Retain the low-load execution constraint. See `docs/patio-verification.md`.
Native candidate is saved as `source/blender/house-patio-candidate.blend`, with
the independent `patio-photo-assets.blend` supplement: 45 asset groups / 75,688
triangles. Reopened native, independent GLB, hinge and layer-inclusion checks
pass. Original sources/photos remain unchanged. No rendered visual acceptance
or public integration is claimed. Acronis flagged generated texture rewrites;
the user confirmed only patio textures were affected, clicked Ignore and
authorized continuation. The generator now skips byte-identical writes.

**Current public release: Sites version 9 (2026-11-26).** The photo patio is now
integrated into Caillou's Plan under decision 0016 and published at the same
public URL. Receipt: `build/sites/patio-publication-receipt.json`; source commit
`b350363cb57fc24e88adc7efdf5a1ded4de6178e`. Twenty anonymous sequential HTTP/hash
checks pass in `build/verify/patio-hosted-delivery.json`. The 4,339,240-byte patio
overlay contains 124 single-material meshes / 45 asset groups / 75,688 triangles,
with 39 Caillou-only collision footprints. It replaces only the native candidate's
eight source components and supersedes the prior wooden patio leaf; French doors
and all original layouts/base assets remain preserved. Canopy follows walk/orbit.
Thirty-nine renderer-free web tests and 321 Python tests pass. No new browser,
heavy rendering, stress or physical-phone checks were run. Re-export via
`npm run patio:export`, then `npm run web:build`; see patio verification.

See `docs/roadmap.md` for live status. The preceding public release was Sites version 8,
published November 24 locally, containing rendering clarity, doorway depth correction
and Caillou wooden/glass exterior doors under decisions 0013 and 0014. Receipt:
`build/sites/clarity-publication-receipt.json`; source commit
`d1482657ee3184360990ef8b1426e5ca83139fe2`. Anonymous sequential HTTP verification
passes 19 checks with exact served file hashes in
`build/verify/clarity-hosted-delivery.json`. This is delivery verification, not a
completed hosted rendering/control or real-phone qualification.

**Latest execution constraint:** the user reported PC crashes/restarts during
verification and explicitly requested publication without intensive or risky
work. Heavy browser/render checks were stopped; no verification/preview/Blender
processes remained in the final process inventory. Do not automatically resume
the interrupted full-house browser suite, concurrent renderers, Blender rendering,
or stress tests on this PC. Prefer the sequential HTTP-only command
`node scripts/build/verify_public_delivery.mjs https://home-walkthrough-dg-2026.mellybih.chatgpt.site`.
The combined build, 321 Python tests, 46 web tests, native/staging checks and
desktop in-app matched living/bottle/hall review passed before interruption.
Front-door clear glass and its Close action were also reviewed. Full integrated
browser and physical-phone qualification remain outstanding; do not infer a
completed browser report from the partial screenshots. Crash cause is unconfirmed.

- Repo skeleton, docs, and conventions: done.
- `core/walkthrough` units/axes/naming, organization, hidden-helper, door, material, registered-albedo, natural-detail and deterministic botanical logic plus geometry/topology validators: done; 306 Python tests and 6 botanical GLB validation tests pass at this checkpoint.
- Source/repo inspection and roadmap requirements: recorded. Node checks cover extraction, UV/texture sharing/alpha, exact image delivery, lossless GLB storage optimization and independent source-geometry preservation. Historical stage test counts are recorded in their verification documents.
- Hosting selected: ChatGPT Sites with public anonymous access. Source hosting selected: GitHub + Git LFS; no Git remote configured yet.
- `source/blender/house.blend` is organized: 1,985 source nodes, 1,786 original meshes, all three layouts, 97 packed original images. Semantic names/collections retain immutable IDs. 15 room footprints, 62 collision proxies, 15 cameras and original spawn are hidden helpers.
- Phases 2 and 3 are complete: nine existing swinging leaves have independent one-second clips; seven closed solid-backed panels remain static. Frame 30 preserves the original open pose; frame 0 is closed. Only eleven source components change parent, each explicitly recorded/validated.
- The organization-stage baseline passed numeric/reopened-file checks, unchanged mesh/UV/material fingerprints, 57 matched views and all door interactions before the material pass. See `docs/organized-scene-verification.md` and decision 0005. `python scripts/build/prepare_scene.py` reproduces that separate candidate; never use its `--update-source` to overwrite the upgraded material source or later manual improvements.
- The local comparison harness is separate from the production viewer. Collision helper height is display-only; source collisions remain horizontal 2-D rectangles with original style membership.
- First PBR material pass: 131 materials / 1,090 original meshes upgraded with shared normals and roughness; nine profiles, 18 packed 2K masters. Original albedo images, protected shader inputs, geometry, UVs, assignments, all layouts and rigs remain unchanged. See `docs/material-verification.md` and decision 0006.
- Reopened material-source checks, 93 matched material views, exact map-alpha checks and nine exported door interactions pass with zero browser/shader errors. The verified candidate replaced production after checks; the prior organized source is backed up under `build/materials/previous-house.blend`.
- Registered albedo/daylight pass: 52 packed 2K color masters refine 88 existing materials / 456 meshes. Retained originals protect pattern registration, palette, edges and alpha. All protected factors, UVs, assignments, geometry, helpers and rigs remain unchanged. Existing lights are calibrated; only the existing sun rotates to its original target. The packed true-linear World EXR and separate web HDR encode the same directional sky. See `docs/refinement-verification.md` and decision 0007.
- Native proof caught and fixed an earlier parent-only collection exclusion defect. Masks now inherit through every descendant. Actual included/visible/renderable source meshes are 882 / 914 / 852 for the three walk-mode layers; the browser's independent style selection was unaffected. Always validate actual membership, not flags alone.
- `npm run export:botanical` is the current production re-export/check command; `export:detail` and `export:refined` require their historical stage inputs. Full reconstruction is organized candidate → first PBR candidate → refinement candidate → natural-detail candidate → botanical candidate. Do not apply earlier-stage promotion commands over later authored improvements. Original alpha-bearing images remain PNG; opaque color uses JPEG. Original IDs/runtime metadata remain in delivery.
- Historical refinement-stage browser review: 93 matched views, 131 compiled upgraded materials and 122 alpha checks per tier, all nine exported doors, zero browser errors. That stage's phone GLB was 14,667,108 bytes / 99.75 MiB estimated imported textures; desktop 33,189,864 bytes / 312.75 MiB; separate HDR 222,185 bytes. These exclude code and additional GPU allocations. The production viewer subsequently added runtime batching; real-phone rendering budgets remain unqualified.
- Reopened refined-source validation and the native Cycles proof both pass. The verified candidate was promoted to `source/blender/house.blend`; its hash is recorded in `docs/refinement-verification.md`. The previous first-pass source is backed up at `build/refinement/previous-house.blend`. Promotion verifies candidate, staged copy and unchanged production hashes before replacement.
- Phase 9 is done: the production viewer supports compact touch/desktop walk/orbit, rooms, retained original styles and existing doors. The public UI is temporarily Caillou-only under decision 0011, with the furniture/bottle revision under decision 0012. Phase 10 remains in progress: Sites version 7 is public and fresh anonymous verification passes; real iPhone/Android and sustained-performance qualification remain. The verified phone GLB is used on every device; lazy style delivery and KTX2 are outstanding. The r128 renderer remains separate QA support. See `docs/viewer-verification.md` and `docs/caillou-verification.md`.
- Natural-surface detail is locally validated: eight materials on 206 existing meshes, 15 packed color/normal/ORM masters, and 200 appended vegetation UV1 maps. Original UV0, mesh positions/normals/topology, material slots, source patterns on registered surfaces, all three layouts and all nine clips remain unchanged. Opaque leaf/bark/grass maps retain the source palette; oak/masonry/deck relief follows existing patterns. See decision 0009 and `docs/detail-verification.md`.
- Historical natural-detail source SHA-256 is `4fb2c4cf65f62db9c126fbaa763ecddc9a1f162f432d4bf7a7e56c49e3b2df11`, matching the verified `build/detail/house-detail.blend` candidate. That stage's saved-state, predecessor, palette and independent exported-geometry checks passed. Its tiers preserved all 1,786 source meshes and 114,533 source triangles exactly; only the declared UV1 attributes were added. Exact BIN-storage deduplication produced a phone GLB of 11,600,180 bytes and desktop GLB of 40,217,000 bytes without changing decoded data.
- Natural-detail local browser acceptance passes 13 checks and 16 matched screenshots with zero browser errors. The production viewer uses the phone tier on desktop and emulated phone; this is not a real-device test. Hash-guarded promotion is recorded in `build/detail/promotion-receipt.json`; the preceding refinement source is retained at `build/detail/previous-house.ddc9c51e9a7547e4574fd115eafd0dee9faf8ce3eeca7256d79275649eb297b2.blend`.
- Natural-detail publication succeeded as Sites version 3 at the same public URL; `build/sites/detail-publication-receipt.json` records the version/deployment and Sites checkout commit `c669253477bfa67c76142d12af35895be1f94eb9`. Eight matched original/detail image pairs and the ready public viewer were reviewed in the in-app browser. `build/verify/public-viewer-hosted.json` confirms a fresh anonymous session received the exact new GLB, HDR and bundle with HTTP 200 and matching hashes; inventory, styles/modes and simultaneous touch/cancel checks pass with zero browser errors. Real phones remain untested; asset sizes are not total first-playable website transfer or measured phone performance.
- Further object detail, rendering/optimization and real-phone release checks remain. Every new publication needs a fresh anonymous URL/asset/control check; successful local checks do not establish that the updated candidate is public.
- Botanical geometry is accepted, promoted and published: one outdoor tree and nine indoor plants now contain 6,296 individual leaves and connected branches across the 96 authorized source components. The other 1,690 source meshes, all object transforms, plant envelopes, three layouts and nine door clips remain protected. Source triangles total 218,217; including helpers, 218,993. Retained original mesh datablocks support exact reversible predecessor validation. See decision 0010 and `docs/botanical-verification.md`.
- Current production SHA-256 is `3f6f8f43280ed83db627ab1504c4d1e6f838756828565292fb80560cdaa52be1`, matching the final corrected-color candidate. Native, both-tier GLB and lossless optimization checks pass. Phone delivery is 14,247,628 bytes; desktop delivery is 41,645,812 bytes. The initial near-black atlas was visually rejected before promotion; final packed/external atlas and recipe bindings pass without tolerance changes.
- Final botanical browser acceptance passes 13 checks with 16 screenshots and zero errors. All eight matched pairs and the live plant preview were accepted in-app. Imported material textures estimate 90.416 MiB across 113 allocation groups; the fresh local preview recorded 14,606,884 response-transfer bytes. These are scoped estimates/local browser measurements, not physical-phone qualification. `build/botanical/promotion-receipt.json` records the guarded replacement and retained `4fb2c4cf...` predecessor backup.
- Historical botanical Sites version 4 was published at the same URL. Receipt `build/sites/botanical-publication-receipt.json` binds source commit `b721b50580f4000acb8ae18252af124175ac6c40` and successful deployment. `build/verify/botanical-hosted.json` confirms anonymous HTTP 200/exact model, HDR and bundle hashes; 1,786 meshes /218,217 triangles, styles/modes and simultaneous touch/cancel checks pass with zero browser errors. The updated public tree and plant were inspected in-app; actual public plant proof is `build/verify/botanical-public-plant.jpg`.

## 6. Decisions and remaining setup

The historical Caillou checkpoint was accepted and published as Sites version 6 under
decision 0011; fresh anonymous verification passes. Separate TV and chair-placement Blender
sources preserve the botanical house/base GLB hashes. The TV overlay is 253,700
bytes; chair geometry is reused through the saved placement manifest. Native,
reopened and independent staging checks pass. Final browser checks pass 12 tests
and five screenshots with zero errors, including reversible original-layout
restoration. The TV/menu and phone/matched original-TV views were accepted;
the safe camera reconstruction fits within 2.069 pixels with adaptive phone FOV.
That version-6 checkpoint had 320 Python and 35 web tests passing.
`export:caillou` re-exports the saved TV and
`caillou:placement -- --verify-existing` verifies the saved chair placement.
`npm run web:assets` stages them after the botanical base. See
`docs/caillou-verification.md` for exact scope and release evidence. Receipt
`build/sites/caillou-only-publication-receipt.json` binds published source commit
`7b3512c46ae62aa9e773a5a5e668dabe0f51003b`; version 5 is historical.
`build/verify/caillou-only-hosted.json` passes 11 checks and three screenshots
with zero errors, exact served asset hashes, restricted UI/URL/API selection,
chair transforms/collider and touch controls. Public in-app TV/menu review
passes; proof image is `build/verify/caillou-only-public.jpg`.

The Caillou-only furniture/bottle update is accepted and published as version 7
under decision 0012. Furniture schema-2
native/reopened checks pass: 15 meshes across six roots translate, ottoman
`.000502` and cup `.000516` are hidden, original geometry/materials/colliders
remain intact, and the Caillou chair footprint follows its revised placement.
The new placement source hash is recorded in `docs/caillou-verification.md`.
The five-bottle supplement also passes native/reopened checks: 15 objects,
6,600 triangles, three shared mesh datablocks/materials and one image. Its
127,676-byte GLB and 406,521-byte Blender source are hash-bound in the same
verification record. Independent staging and the production build pass. The
current unit checkpoint is 321 Python and 37 web tests passing. All 14 local
browser checks pass with seven screenshots and zero errors; matched previous/new
seating and bottle views were accepted in-app. Sites version 7 published at
`2026-11-25T03:27:00.761885Z`; receipt
`build/sites/caillou-furniture-publication-receipt.json` binds commit
`e5281716900c4c09b4f914ec72637b69d4d1e4d2`. Fresh anonymous
`build/verify/caillou-furniture-hosted.json` passes 13 checks/three screenshots
with zero errors and exact house/TV/bottle/HDR/bundle hashes. The public seating
corner was accepted in-app; proof is `build/verify/caillou-furniture-public.jpg`.
Physical iPhone/Android qualification remains outstanding.
`npm run caillou` now builds all four supplements;
`npm run caillou:bottles` builds/checks bottles after the placement support record
exists. `npm run caillou:doors` builds/checks the exterior-door supplement;
append `-- --verify-existing` to recheck its saved source/export. New clarity and
exterior-door release results must come from the new reports, not version 7.

The five original roadmap questions are answered in `docs/roadmap.md`. Remaining setup facts (such as the exact GitHub repository) are tracked separately. Do not reinterpret unknown real-world measurements as permission to alter the HTML layout. Ask only for unresolved user choices needed for the next action; implementation choices within the recorded requirements can proceed.


**Latest Bailey quality checkpoint (2026-11-26):** Sites version 17 published, commit `4e8e4896a8b1e9ce1d94c43224169b23124bc10d`. Decision 0025 fixes TV/material family classification, doubled doors, supports, PBR detail, furniture scale, dining and bedroom clearance. Native Bailey placement manifests move bed/decor north 0.35 m and dresser/decor east 0.20 m; Caillou/base sources remain unchanged. Three supplements load on selection and are disposed on switching. 54 web/321 Python tests, 48 static routes, all 45 door-inclusive room routes and bounded 720x480 still-frame review pass. Anonymous delivery passes 25 exact-file checks. See docs/bailey-verification.md. Keep the low-load constraint; no full-suite/stress/physical-phone qualification is claimed.

**Latest placement polish (2026-11-26):** Sites version 18 published under decision 0026, commit `3eafa7036f686fcd286f90177999dc1a75aa589e`. Bailey seating now forms a coherent rug/chair/table/lamp group away from the entry, with a reserved one-metre circulation band. Round coffee-table spacing and chaise support improved; retained bench/pot and floor lamp now have colliders. Caillou/base protected. 54 web/321 Python tests, 54 static clearance checks, 45 actual-door room routes, sequential 720x480 still review and 25 hosted exact-file checks pass. See docs/bailey-verification.md; retain low-load constraints.

**Latest Bailey alignment (2026-11-26):** Sites version 19 published under decision 0027, commit 0236f2b5fa0f3898eb70456f545c508e8eefeed1. All Bailey media groups center on the measured half wall; sofas sit 3 cm from the wall, lounge chairs face their coffee tables, sofa artwork and seating accessories align. V2 extra chair removed; Caillou/base unchanged. 54 web/321 Python tests, static clearances, 45 actual-door room routes and bounded still-frame visual review pass. 25 anonymous exact-file checks pass. See docs/bailey-verification.md. Preview stopped; retain low-load constraint.

**Latest Bailey correction (2026-11-26):** Sites version 20 published under decision 0028, commit 8f1edea0c9c719b7b221590c2a2842381587a2da. User explicitly supersedes coffee-table-facing chair: all Bailey lounge chairs now face TV. Sofas move 0.45 m away from dining, with artwork and v3 chaise following. TV/console centering and Caillou remain unchanged. 54 web/321 Python tests, 54 static clearances, 45 actual-door room routes, bounded still review and 25 hosted file checks pass. Preview stopped.

**Latest night lighting (2026-11-26):** Sites version 21 published, commit d2e8b07fcc2d626d35caf7b8334deef70dfc10a3, decision 0029. Coffee tables now center on moved sofas in all Bailey versions; v3 table moves forward to clear chaise. Time-of-day menu switches daylight/night; shared links preserve time. Shared Blender context adds 37 fairy bulbs and two street lamps, two material batches, no textures, four unshadowed night-only pooled lights. Caillou furniture and house unchanged; exterior additions apply to all current presentations. 54 web/321 Python tests, 54 static routes, 45 actual-door routes, bounded day/night still review and 25 anonymous delivery checks pass. Preview stopped. Keep low-load constraints; real-phone performance unqualified.

**Latest Lexus driving (2026-11-26):** Sites version 22 published under decision 0030, commit 8f43a0361b52bfcfed72969377535e6064f87b86. Native separate lexus-driving-rig.blend plus config/lexus-driving-rig.json binds four wheel pivots without altering vehicle geometry/materials. Menu/near-car entry, chase camera, keyboard/touch steering, acceleration/reverse/brake, park/exit and reset. Driving constrained to paved footprint; parked walking collider follows car. 57 web/321 Python tests, bounded in-app enter/move/turn/exit review and 25 anonymous exact-file checks pass. Source vehicle and base house unchanged. See docs/driving-verification.md. Preview stopped. Continuous gameplay/real-phone qualification remain outstanding; retain low-load execution constraints.

**Latest vehicle follow-up (2026-11-26):** Sites version 23 is published under decision 0031, commit 55c171261b1186e372a4d34b7f20d94abebb8230. Supersedes version-22 paved-only restrictions: streets, curbs and open grass are drivable, with solid structures, drainage and world edges blocked. SAT footprint checks, sliding contact and tighter steering reduce snagging. Five native signal lenses add brake/reverse lamps; C toggles chase/left-seat driver view with bounded drag look. Original vehicle/base source unchanged. 58 web/321 Python tests and 26 exact public delivery checks pass; bounded single-frame driver/lamp/grass/exit review passed. See docs/driving-verification.md. No stress tests or continuous/physical-phone qualification; preview stopped.

**Latest car prompts/fitted lamps (2026-11-26):** Sites version 24 published under decision 0032, commit 4ad5966a5e9492ce39cd0d31beed6990aee359f3. User rejected external signal blocks; removed them and their GLB. Native rig now binds three existing inner lamp surfaces (boot5.001/boot9 brake, boot8 reverse); runtime clones their textured materials for restrained emission. No new lamp geometry. Nearby E/tap enter prompt, explicit E exit/C camera/R center helpers and held-button feedback adapt to keyboard or touch. 58 web/321 Python tests, bounded keyboard/FPV/touch-mode/close-up lamp review, 25 public exact-file checks pass. Real touch devices and continuous gameplay unqualified; preview stopped. See docs/driving-verification.md.

**Latest surroundings/driver/HUD/v3 update (2026-11-26):** Sites version 25 published, commit bcdec27295230212602c6c3ee35760b333d8ba8e, decision 0033. Raised driver eye 10 cm; HUD collapses to speed/controls/camera/exit, initially compact on touch. Earth/Maps-informed estimated roads and open grass now expand to world bounds [-112,92,-112,67] glTF X/Z. Eleven nearby low-poly houses, eleven added trees, eight extra street/field fixtures; 12 total unshadowed night pools. Context 7,176 triangles/549,236 bytes/10 batches/no textures. New footprints block vehicle and walking collisions. V3 coffee table moves 85 cm sofa-ward (N=1.95), opening 1.51 m to console; other layouts unchanged. 59 web/321 Python/54 route checks and 25 public exact-file checks pass. Bounded day/night/driver/HUD review completed; table clearance numerical. Preview stopped; retain low-load constraint.

**Latest tree/driveway/exit update (2026-11-26):** Sites v26, commit ff3981d32f3a67fcedde0ab7f43a2d48e4e7ed3c, decision 0034. Exit searches nearby safe walking spots and restores input/focus locally. User-marked second driveway connects apron to perpendicular street with curb opening. All 18 context crowns replace blobs with one shared 1,000-leaf/branch prototype, existing botanical atlas reused; native material preserved, export placeholder bound at runtime. Context 26 objects / 9 unique meshes / 262,440 instanced triangles / 974,696 bytes / no extra texture allocations. Budget validators updated to 300k triangles/1.2MB. 60 web/321 Python and 25 public exact-file checks pass; bounded visual review completed. Original house/tree/interiors unchanged. Preview stopped; low-load constraint remains.

**Captain Toad / fuller foliage follow-up (2026-11-26):** Decision 0035 authorizes the supplied Dola CC BY 4.0 character, native idle/walk/run clips, shared roaming with door control, persistent banish/summon, lightweight articulated vehicle-impact ragdoll and denser context canopies. Separate native source `source/blender/captain-toad.blend`; rebuild via `python scripts/build/captain_toad.py`. Web staging now includes `prepare_captain_toad_assets.mjs`. Context revision 6 broadens leaves without new triangles/textures. See `docs/captain-toad-verification.md`; published as Sites version 27, commit `8d12a2cbea4cd491476fff0d99e024080a404286`, with all 26 anonymous exact HTTP checks passing. Preserve the low-load constraint.

**Latest publication: Sites v28 (2026-11-26 local)** — Toad original synthesized sounds with saved mute; 12-second outdoor start roughly 18 feet ahead of parked car and longer lawn route; nearby clear-ground summon with off-thread route reconnection (beside vehicle when driving); both front leaves and rear patio door initially/reset closed. In-car layout switching now retains car transform and camera view. 70 web / 321 Python tests, focused still-frame UI checks and 26 anonymous exact HTTP delivery checks pass. Receipt `build/sites/toad-sounds-summon-publication-receipt.json`, commit `5fc6167483d9323d14d519b497ec9954fbb0284b`. See `docs/captain-toad-verification.md`. No heavy render, stress or real-phone audio qualification.

**Latest default / Sites v29 (2026-11-26 local):** User selected Bailey v3 and night mode for fresh visits, superseding v1. Explicit shared layout and `time=day` URLs remain authoritative. Staging sets `presentations.default=bailey_v3`; viewer chooses night unless URL explicitly requests day. 70 web / 321 Python checks pass; v29 commit `2c82648a4272f7ddb796781f58640576edb32d22`, receipt `build/sites/bailey-v3-night-default-publication-receipt.json`, 26 exact anonymous HTTP checks in `build/verify/bailey-v3-night-default-hosted.json`. No rendering or stress run needed for this default-only change.

**Latest publication: Sites v30 (2026-11-26 local)** — Toad walks .95 m/s, runs 1.9 m/s, smoothly accelerates with matched clip playback, pauses only .4 seconds every third leg, starts after 3 seconds, and catches up at 2.6 m/s when launched >4 m off-route (normal again within 1.5 m). Door slowdown/collision checks remain. 72 web / 321 Python tests pass and 26 exact anonymous HTTP checks pass. Commit `393bc4147b13aa7edbb34c74e4b6191437ddbecf`; receipt `build/sites/toad-pacing-publication-receipt.json`; delivery `build/verify/toad-pacing-hosted.json`. Defaults remain Bailey v3/night. No heavy rendering or stress checks.


- Fast carjack / night polish (decision 0036): implemented recovery sprint, safe player exit, brief collision-aware joyride, park/exit and resumed normal route. Added native flush porch/carport lighting, balanced indoor night fill, and supported fruit-plate placements in all Bailey layouts. Focused single-frame review completed with zero browser errors after correcting the scoped vertical placement contract; carjack phases idle/chase/ride/exit completed, player walking restored and NPC resumed walking with blockedTime=0. Published Sites v31 (commit 4ebfc16281503a7058ccbf7abeeb6fdb2a2543df). 77 web / 321 Python checks pass; 26 anonymous exact-file HTTP checks pass. Receipts: build/sites/toad-carjack-publication-receipt.json and build/verify/toad-carjack-hosted.json. Physical-phone/performance qualification remains outstanding.
