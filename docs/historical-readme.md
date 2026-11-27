# Home 3D Walkthrough

Caillou's Plan also includes a lightweight white 2021 RX350 approximation in the
driveway. Its editable Blender source is `source/blender/caillou-lexus.blend`;
rebuild with `npm run caillou:lexus` and `npm run web:build`. Four side doors use
the viewer's existing Open/Close control. See `docs/lexus-verification.md` for
the approximation scope and low-load checks.

## Photo patio Blender candidate

Open `source/blender/house-patio-candidate.blend` for the full-house photo-led
patio model, or `source/blender/patio-photo-assets.blend` for the isolated editable
assets. All eight patio reference photos were reviewed; dimensions are estimated
as authorized. The candidate contains 43 outdoor asset groups, including dining
and lounge furniture, grills, flowers, utilities, deck/canopy,
fences, shed and an orange glazed door bound to the original hinge.
The expanded fenced yard follows approximate Google Earth ruler observations
in `config/backyard-footprint.json`; `config/soft-daylight.json` softens daylight.
See `docs/yard-lighting-verification.md` for measurements and verification limits.

With the generated textures available, `python scripts/build/patio_photo.py`
rebuilds and reopens both Blender files sequentially, without rendering or changing
the production house. Run `python scripts/build/verify_patio_glb.py` for the
independent export check. Full texture/HEIC reproduction commands, photo inventory,
validation evidence and known approximations are in
[patio verification](docs/patio-verification.md). The patio is published in
Caillou's Plan as Sites version 10, with the stacked folding chairs and leaning
folded tables removed. `npm run patio:export` derives the lightweight
web supplement; `npm run web:build` integrates it without changing the base house.

An interactive 3D walkthrough of a single-story home, built as a Blender-to-web pipeline:

```
Blender 5.3 (.blend)  ->  baked PBR textures  ->  glTF 2.0 (.glb)  ->  optimized .glb  ->  three.js viewer (static site)
```

The original single-file web version is preserved in `reference/original-walkthrough/index.html`. Open it in a browser to see the starting point. It loads three.js from a CDN, so it needs an internet connection.

The upgrade must preserve its exact layout, existing objects, proportions, placement, and three staging variants while improving materials, surface detail, and lighting. The HTML remains the fidelity reference after Blender becomes the production source; real-world measurement accuracy is unverified.

The botanical stage has explicit permission to replace the existing foliage
blobs with individual leaves and connected branches. This exception is limited
to 86 foliage meshes and their 10 existing trunk/stem meshes. Their source IDs,
object transforms, plant placement and overall envelopes remain protected;
unrelated geometry and all three layouts remain unchanged.

The later Caillou's Plan request adds a separate presentation with an oversized
GTA VI television and the green armchair moved back toward the window. The TV
uses a small Blender overlay; the chair reuses existing geometry through a
separate Blender-authored placement. The underlying house and original layouts
remain unchanged; the media console was already centered beneath the TV.
The latest request temporarily exposes only Caillou in the public viewer through
a reversible presentation flag. The Caillou-only furniture revision is now
published as Sites version 7; fresh anonymous verification passes.
This revision removes the ottoman, shifts the chair/lamp/round
table toward the sofa and adds the requested Smirnoff Ice bottles. Its furniture
and five-bottle supplements have passed native/reopened and independent staging
checks; all 14 local browser checks and matched visual review also pass.
All 13 anonymous hosted checks pass, and the public seating corner was reviewed
in-app. Version-6 evidence is retained as a historical checkpoint.
See [Caillou verification](docs/caillou-verification.md).

A rendering-clarity follow-up is published in version 8: bounded higher pixel resolution,
less softening of fine texture detail, selected native higher-resolution color
images and lossless bottle-label delivery. A scoped depth-order correction is
also included for coplanar opening surfaces. All accepted geometry and
placements remain unchanged. Verification scope and limitations are tracked in
[clarity verification](docs/clarity-verification.md).
The user also requested wooden rails/stiles and clear centers for the three
existing exterior leaves. That Caillou-only supplement is published and
reuses the existing hinges/animations; internal doors and original layouts stay
unchanged. See [exterior door verification](docs/exterior-doors-verification.md).

**[Open the public walkthrough](https://home-walkthrough-dg-2026.mellybih.chatgpt.site/)** — Sites version 8 adds clearer rendering/textures, corrected doorway edges and wooden exterior doors with clear glass centers. The base house and original layouts remain unchanged. The combined build, 321 Python/46 web tests, native/staging checks and desktop visual comparisons passed. After reported PC restarts, the user requested lightweight verification and publication: 19 anonymous HTTP delivery checks pass; the full new browser/phone suite remains incomplete. Source hosting is **GitHub + Git LFS**; no remote is configured yet. See [clarity verification](docs/clarity-verification.md).

For low-load published-file verification (no renderer or browser):
`node scripts/build/verify_public_delivery.mjs https://home-walkthrough-dg-2026.mellybih.chatgpt.site`.
Do not automatically resume heavy rendering/verification on this PC; see the latest execution constraint in `AGENTS.md`.

**Agents and new contributors: read [`AGENTS.md`](AGENTS.md) first.**

## Quick start

Requirements: Git with Git LFS, Python 3.13 (3.11+ works for core only), Blender 5.3, and Node.js 22.12+ for the production viewer (the original extraction/verification package supports Node 20+).

```powershell
git lfs install
git clone <repo-url> "A:\_VS-Code Repos\home-3d-walkthrough"
cd "A:\_VS-Code Repos\home-3d-walkthrough"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m pytest
python scripts/build/check_env.py
```

`requirements-dev.txt` covers the pure-Python core, tests and independent image verification (NumPy/Pillow). `requirements-blender.txt` installs headless Blender (`bpy` 5.3) for machines without a Blender desktop install, such as cloud agents and CI.

## Run the production viewer

The phone-first viewer is implemented in `web/`, separately from the original
comparison harness. With the verified botanical exports reproduced using the
candidate workflow and separate TV supplement below:

```powershell
npm ci
npm --prefix web ci
npm run caillou
npm run web:assets
npm run web:dev
```

Open `http://127.0.0.1:4175/`. The initial version uses the verified phone-tier GLB
on all devices, with all three styles in the same download. It supports a compact
walk/orbit interface, room and style menus, and the existing swinging doors.
Caillou's Plan is the only public presentation for now, with its requested
TV-facing view. Layout selection is hidden; old layout links and selection APIs
resolve to Caillou. The original three layouts remain in the project and return
when `presentations.singleDisplay` is cleared. Selecting a room overrides the
initial TV view.
Lazy style assets and KTX2 delivery remain future optimization work.

`npm run web:assets` copies the model and HDR byte-for-byte after checking their
recorded hashes, and generates the runtime metadata from the preserved source.
The default inputs are `build/verify/botanical-mobile-optimized.glb`, the verified
environment and extraction/botanical records, followed by the checked 253,700-byte
Caillou TV overlay, furniture placement manifest, bottle supplement and configuration.
It then stages the eight verified higher-resolution color sidecars and the
235,448-byte exterior-door supplement, validating their source/export hashes.
On a fresh checkout, reproduce
the extraction and required candidate stages below before staging these files.
To inspect the already-published surface-detail stage separately, run
`node scripts/build/prepare_web_assets.mjs --stage detail` followed by
`npm --prefix web run dev`; the generic `web:build` command stages botanical assets
plus the current Caillou supplements.

## Build the Caillou presentation supplements

With the current house source and extraction records present, run
`npm run caillou`. It builds all four separate sources:
`source/blender/caillou-tv.blend`, `source/blender/caillou-placement.blend`,
`source/blender/caillou-bottles.blend` and
`source/blender/caillou-exterior-doors.blend`, then reopens them for validation.
The TV, bottles and exterior doors produce overlay GLBs; furniture produces an absolute
placement/removal manifest that reuses original geometry and materials.
The production house hash is guarded throughout.
For an existing verified supplement and overlay receipt, run `npm run export:caillou`
to preserve the TV source bytes. Recheck the saved furniture placement with
`npm run caillou:placement -- --verify-existing`; omit the option to rebuild it.
Run `npm run caillou:bottles` to build/check only the bottle supplement, or
`npm run caillou:bottles -- --verify-existing` to recheck its saved source and
export without rebuilding. Build the placement first because the main bottle
uses its moved-table support record.
Run `npm run caillou:doors` to rebuild/check the exterior-door supplement, or
`npm run caillou:doors -- --verify-existing` to recheck its saved source/export.
No full house rebuild or promotion is needed.

The 1.70-scale television retains its bottom/center and depth and clears the
ceiling beams. Its official 1024 × 576 GTA VI image has source/copyright
attribution alongside the artwork. Build with `npm run web:build`, serve the
production preview on port 4175, then run
`node scripts/build/verify_caillou_viewer.mjs`. This checks the restricted
presentation, declared furniture/bottle changes, TV framing and reversible
original-layout restoration on desktop and touch viewports. Its current reports
are `build/verify/caillou-furniture-local.json` and, when given the public URL,
`build/verify/caillou-furniture-hosted.json`; neither is accepted until that run
passes. Publication is a separate Sites step. See
[decision 0011](docs/decisions/0011-caillou-tv-presentation.md) and
[decision 0012](docs/decisions/0012-caillou-furniture-and-bottles.md).

## Build botanical branches and leaves

This stage is accepted, promoted to `source/blender/house.blend` and published.
Re-export the packed production source without rebuilding its geometry:

```powershell
npm run export:botanical
```

For reconstruction, start with the verified preceding natural-detail source,
available locally as `build/detail/house-detail.blend` or its hashed backup in
the botanical promotion receipt. A build neither promotes nor publishes:

```powershell
npm run botanical -- --input build/detail/house-detail.blend
```

The wrapper writes `build/botanical/house-botanical.blend`, reopens it for strict
validation, exports both texture tiers, deduplicates exact binary storage and
checks exported geometry. The 86 foliage replacements use opaque shaped leaves
and tapered branches; 10 existing trunks/stems receive connected scaffolds.
Retained original meshes let the checker restore the predecessor in memory and
validate all protected data without saving that temporary projection. Added
topology is allowed only on those 96 recorded source IDs. Other meshes, source
object transforms, layouts, collisions, helpers and nine door clips stay intact.

To validate already generated candidate-bound exports without another export:

```powershell
python scripts/build/botanical_scene.py --verify-existing --input build/botanical/house-botanical.blend
```

To export an existing botanical candidate again without rebuilding its geometry:

```powershell
npm run export:botanical -- --input build/botanical/house-botanical.blend
```

For a botanical-only reconstruction check, stage that base without the separate
Caillou supplement, then test the production renderer:

```powershell
node scripts/build/prepare_web_assets.mjs --stage botanical
npm --prefix web run build
npm run web:test
npm --prefix web run preview -- --host 127.0.0.1 --port 4175
# In another terminal, also serve the original comparison source:
npm run verify:serve
# With both servers running:
node scripts/build/verify_botanical_viewer.mjs
```

The botanical browser report checks the exact candidate and mobile export on
desktop and emulated phone viewports, including the declared geometry changes,
protected source content, layouts, materials, doors and matched plant/tree views.
Review the generated comparison images before promotion. Promotion is separate:

```powershell
npm run botanical:promote -- --browser-report build/verify/botanical-browser-report.json
```

This requires passing candidate/asset-bound saved, geometry and browser proofs,
checks that production still matches the predecessor, and retains a hashed
backup under `build/botanical/previous-house.<sha256>.blend` before atomic
replacement. `npm run export:botanical` reproduces the packed production source's
delivery assets. Earlier-stage promotion commands
must not overwrite that newer source. Sites staging/publication remains a
separate step; real-phone testing is still outstanding.

## Export natural surface detail

The historical surface-detail stage used for version 3 is reproduced with an
explicit `--input build/detail/house-detail.blend`. It exports the packed
Blender source, reopens and validates it, then deduplicates identical binary
storage without changing any geometry, textures, source identities or clips.
Its explicit `--stage detail` asset command requires candidate-bound validation receipts.

```powershell
npm run export:detail -- --input build/detail/house-detail.blend
node scripts/build/prepare_web_assets.mjs --stage detail
npm --prefix web run build
# With the local viewer running on 4175:
node scripts/build/verify_detail_viewer.mjs
```

To reconstruct this stage, first reproduce the historical refinement candidate
below, then run `python scripts/build/detail_scene.py --input
build/refinement/house-refined.blend`. The result is a separate candidate;
production is never replaced during a build. After browser verification,
`npm run detail:promote -- --browser-report build/verify/detail-browser-report.json`
promotes only the hash-bound verified candidate and backs up the prior source.
Use `--verify-existing --input build/detail/house-detail.blend` to validate and
optimize already exported candidate-bound assets without regenerating them.

The pass adds leaf, bark and lawn textures plus relief aligned to the existing
oak, masonry and deck images. All original vertices, UV0, material assignments,
silhouettes and layouts remain unchanged. The extra vegetation UV channel only
controls texture scale. See [decision 0009](docs/decisions/0009-natural-surface-detail.md)
and [detail verification](docs/detail-verification.md). Older material/refinement
commands below reconstruct historical stages; do not promote them over this one.

Build and run the current Caillou browser checks (the TV/placement/bottle supplements
must already be reproduced with `npm run caillou`):

```powershell
npm run web:build
npm run web:test
npx playwright install chromium
# While the development or preview server is running on port 4175:
node scripts/build/verify_caillou_viewer.mjs
```

Vite writes static output to `web/dist/`. `npm run web:stage` prepares the isolated
Sites checkout at `build/sites/home-viewer/`, including the public source and
verified delivery assets. The Sites project binding is `web/.openai/hosting.json`;
staging does not publish the website. Publication and clean anonymous-browser
results are tracked in [viewer verification](docs/viewer-verification.md).
Chromium touch/viewport tests do not certify real iPhone or Android performance.

## Reproduce the unchanged Blender baseline

For the current organized scene with door rigs, use the next section. This
baseline command is retained for inspecting the earlier extraction stage.

Run from the repository root. The first two commands install the pinned extraction dependencies and their Chromium browser:

```powershell
npm ci
npx playwright install chromium
python scripts/build/rebuild_baseline.py
node scripts/build/verify_roundtrip.mjs
```

The baseline command discovers Blender 5.3 on PATH or in its standard Windows installation directory. Otherwise pass `--blender "path/to/blender"` or set `BLENDER_EXECUTABLE`. It executes the preserved HTML through a seeded build copy, imports every mesh/layout, validates world-space positions and topology, reopens the saved file to check packed data/view layers, and produces:

- `source/blender/house.blend`: packed source file with all three layouts selectable through Blender's **View Layer** selector (`style.oxblood_olive`, `style.teal_rust`, `style.sage_sand`).
- `build/extract/`: the original-frame bootstrap GLB, full source manifest, original canvas PNGs, and reference screenshots.
- `build/verify/`: a meter-based Blender roundtrip GLB, numerical validation report, visual report and matched-view screenshots.

The importer refuses to replace an existing `house.blend`. To repeat a **generated baseline only**, use `python scripts/build/rebuild_baseline.py --overwrite-baseline`. Do not use that flag after authoring improvements; later authoring/export stages must preserve those changes. `--skip-extract` reuses an existing extraction after checking its source/GLB hashes.

For interactive inspection, run `node scripts/build/serve_verification.mjs --port 4174` and open `http://127.0.0.1:4174/`. It compares the seeded original with Blender-exported geometry/PBR materials at 19 matching cameras across all styles. It uses source lighting and restores unsupported bump/shadow metadata; it is a local verification tool, not the production viewer or a mobile performance test.

The original random details are frozen into a reproducible seed, not claimed to match the random state of a previously opened live artifact. No detail or material upgrades are performed by this command. See [decision 0004](docs/decisions/0004-deterministic-baseline-import.md).

## Reproduce the organized Blender scene

With the same installed dependencies:

```powershell
python scripts/build/prepare_scene.py
```

This reconstructs a fresh baseline under `build/organize/`, assigns source-traced
semantic names/collections, adds 15 hidden room footprints, 62 collision proxies,
15 cameras and the original spawn, and rigs nine existing swinging doors. It
saves `build/organize/house-organized.blend`, reopens and validates that file,
exports/verifies all nine animations, and compares 57 matched views. It preserves
the current production file. Do not add `--update-source` here: that would replace
the upgraded production materials with the earlier organized baseline. Use
the appropriate `export:detail` or `export:botanical` command for the stage
currently stored in production.

Keep reconstruction outputs separate from both generated upgrades and manual
authoring work. `--skip-extract` reuses a hash-checked existing extraction;
`--blender` selects the pinned executable.

In Blender, use the **View Layer** selector for the three layouts. Frame **30**
is the original open-door pose; frame **0** closes the nine rigged leaves. Each
door also has an independent `door.<room>.<number>.open` action. The seven closed
closet/pantry/bifold fronts stay static. Helpers are hidden from rendering and
viewport display; use their collections and Alt-H when inspecting them. Collision
wire boxes preserve 2-D runtime bounds; their height is display-only.

To check the generated organized candidate without editing it (the current
production source includes material upgrades and uses the checker below):

```powershell
blender --background build/organize/house-organized.blend --python-exit-code 1 --python scripts/blender/check_prepared_scene.py
node scripts/build/serve_verification.mjs --port 4174
# In another terminal, while the comparison server is running:
node scripts/build/verify_interactions.mjs
```

The local comparison now includes door selection, open/close playback, and
**Restore original door poses**. It remains an authoring proof, not the public viewer.
See [decision 0005](docs/decisions/0005-organized-source-helpers-and-door-rigs.md).

## Build the first PBR material pass

This historical stage changes only declared
surface normals and roughness. Original albedo, patterns, UVs, material assignments,
geometry, helpers and animations remain intact in the authoring file.

For complete material reconstruction from the immutable HTML, use that organized
candidate as the input instead:

```powershell
python scripts/build/upgrade_materials.py --input build/organize/house-organized.blend
```

Reconstruction writes `build/materials/house-materials.blend` and refuses to
reapply over an already upgraded input. Preserve later authoring edits; do not
promote this earlier stage over the refined source. Export/check the historical
candidate with `python scripts/build/upgrade_materials.py --export-only --input build/materials/house-materials.blend`.

The 2K normal/ORM masters are packed into Blender and recorded under
`assets/textures/baked/pbr/`. Delivery copies use filtered 256px phone or 1024px
desktop detail maps and original-sized albedo up to 512px. Opaque color delivery
copies use JPEG; images with any partial transparency remain PNG.
Full provenance stays in Blender; delivery omits only three redundant JSON fields.
Source IDs and all runtime layout, helper and door properties remain exported.

For local comparison:

```powershell
npm run verify:serve
# Another terminal:
node scripts/build/verify_materials.mjs
node scripts/build/verify_interactions.mjs --url "http://127.0.0.1:4174/?asset=mobile"
```

Open `http://127.0.0.1:4174/?asset=mobile` for phone texture delivery or
`?asset=master` for the desktop 1K tier (the URL label is not the full 2K authoring
master). The comparison offers all three layouts and matched room/material views.
The baseline remains available without an `asset` query.

The local r128 material adapter supplies independent normal/ORM UV transforms and
shares texture storage; it keeps the original renderer/lighting for comparison.
The production viewer uses its own pinned current renderer. Compressed textures,
asset splitting and real-phone testing remain. See [decision 0006](docs/decisions/0006-source-faithful-pbr-material-pass.md).

## Reproduce the historical refined materials and daylight

For the previous refinement-stage candidate, export and validate without resaving its packed masters:

```powershell
python scripts/build/refine_scene.py --input build/refinement/house-refined.blend --export-only
```

On a fresh checkout, first run `python scripts/build/prepare_scene.py` to regenerate
the immutable source extraction and comparison assets without replacing production.
The refined export restores its material plans from embedded Blender metadata.
It produces `build/verify/refined-mobile.glb`, `refined-desktop.glb`,
`daylight-environment.hdr` and `refined-lighting.json`, reopens the saved source,
checks both delivery tiers and exercises all nine door clips.

The 52 registered 2K albedo masters refine 88 existing materials. They retain the
original pattern positions, color character, edges and transparency. Original
images remain packed alongside the replacements. Shared normal/ORM masters and
protected shader factors are preserved. Phone albedo dimensions range from 256
to 512px for refined surfaces; desktop uses 512px or 1K, according to the embedded
plan. This keeps authoring resolution separate from delivery cost.

Existing lights receive a calibrated daylight setup and an independently delivered
environment for reflections. The local QA viewer adds a single shadow key and
optional contact shading. No objects or fixtures are added; all light positions
and the three original layouts stay fixed. The lighting recipe is
`config/refined-lighting.json` and is embedded with the validation record.

To reconstruct this stage from the first material candidate:

```powershell
python scripts/build/refine_scene.py --input build/materials/house-materials.blend
```

This writes `build/refinement/house-refined.blend` and runs the full verification
gate. Optional `--update-source` backs up the current production file to
`build/refinement/previous-house.blend`, checks that it has not changed during the
build, and atomically promotes the verified candidate. Do not reconstruct over
later manual improvements. Export-only never replaces or resaves the source.

For interactive comparison, run `npm run verify:serve` and open
`http://127.0.0.1:4174/?asset=refined_mobile&lighting=daylight&view=living`.
Use `asset=refined_desktop` for the desktop tier; `lighting=source` restores the
original lighting for inspection. The seeded original remains in the left pane.
The comparison supports all three styles and source-matched views.

Optional native Blender proof (temporary camera; no source save):

```powershell
blender --background --python-exit-code 1 --python scripts/blender/render_refined_proof.py -- --input source/blender/house.blend
```

The QA viewer remains separate from the production website. Draw-call reduction,
KTX2 compression, asset splitting, adaptive effects and real-phone testing remain
release work. See [decision 0007](docs/decisions/0007-registered-albedo-and-daylight.md).

## Layout

| Folder | Contents |
|---|---|
| `docs/` | Architecture, binding conventions, source-scene notes, roadmap, decision records |
| `config/` | Deterministic extraction seed, source and capture settings |
| `reference/` | The original HTML walkthrough (read-only) |
| `core/` | Python package `walkthrough`: units, axis transforms, naming rules |
| `scripts/blender/` | Scripts that run inside Blender |
| `scripts/build/` | Export, optimize, and validate scripts that run outside Blender |
| `source/blender/` | `.blend` source files (Git LFS) |
| `assets/` | Texture sources, baked maps, HDRIs (Git LFS) |
| `web/` | Phone-first production three.js viewer and static build |
| `build/` | Generated output, not tracked |
| `tests/` | pytest suite |

## Status

The repository includes deterministic extraction, an organized Blender source,
hidden room/collision helpers, nine independently rigged doors, registered 2K
material masters, calibrated daylight and separate phone/desktop exports. The
local renderer adds environment reflections and optional contact shading. Actual
native view-layer membership is checked for all three original layouts.
The phone-first production viewer is implemented and publicly deployed through
ChatGPT Sites. Anonymous access, asset identity and representative hosted touch
controls passed. Public access and browser/device results are recorded in
[viewer verification](docs/viewer-verification.md).
The botanical base was accepted in version 4 with native/export/browser proof.
Historical version 6 added only the authorized Caillou TV and chair placement;
320 Python tests, 35 web tests, 12 local browser checks and 11 anonymous hosted
checks pass. The earlier botanical 14.61 MB local response-transfer measurement
predates the TV supplement and is not a current transfer or phone-performance
claim. Further object detail, optimization and real-phone evaluation remain.
The furniture/bottle follow-up passes 14 local browser checks/seven screenshots
and matched visual review; version 7 is published with 13 anonymous checks and
public in-app review passing. Its current unit-test
checkpoint is 321 Python and 37 web tests passing.

See [botanical verification](docs/botanical-verification.md),
the [refinement verification results](docs/refinement-verification.md),
[first material-pass results](docs/material-verification.md),
[organized-scene verification](docs/organized-scene-verification.md),
[`docs/roadmap.md`](docs/roadmap.md), and the
[fidelity/mobile/hosting decision](docs/decisions/0003-fidelity-mobile-public-delivery.md).

### Imported Lexus and lightweight context

`npm run caillou:lexus` exports the detailed placed car and verifies decoded compression. `npm run caillou:context` rebuilds the separate selected-area neighborhood Blender supplement and GLB. `npm run web:build` stages both with the existing house and patio. See decision 0022 and `docs/imported-lexus-verification.md`. No render is required.

### Bailey design mockups

`npm run caillou:bailey` builds three native supplements, packed original finish maps and placement/material manifests from the staged base inventory. `npm run web:build` stages the four-presentation viewer. Sources are `source/blender/bailey_v1.blend`, `bailey_v2.blend`, and `bailey_v3.blend`. Decision 0024 records Pinterest references and authorized design changes.

Driving wheel rig: run `python scripts/build/lexus_driving_rig.py` to regenerate the separate Blender rig and its manifest, then run `npm run web:build`. Driving covers streets, curbs and open grass within the modeled ground; solid structures and the drainage channel remain blocked; use the viewer menu's Drive the Lexus button. WASD/arrows drive, Space brakes, E parks/exits, C toggles driver/chase view; drag to look in driver view. Brake and reverse lamps follow input. Touch pedals support simultaneous steering. Reset car returns to driveway. No physics-engine dependency.



### Captain Toad and fuller outdoor trees

`python scripts/build/captain_toad.py` rebuilds the supplied rig and its three clips.
`python scripts/build/neighborhood_context.py` rebuilds the shared fuller canopies.
`npm run web:build` stages both, verifies source hashes and generates variant-specific roaming circuits.
The menu offers Banish Toad / Summon Toad; this choice is saved on the visitor’s device.
See `docs/captain-toad-verification.md` and decision 0035 for scope and checks.
