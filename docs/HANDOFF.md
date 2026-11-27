# Owner and Claude handoff

## Current checkpoint

This repository contains the editable project behind
https://home-walkthrough-dg-2026.mellybih.chatgpt.site/ .
The handed-off release is **Sites v31**, published November 26, 2026 local time.
Its Sites source commit is `4ebfc16281503a7058ccbf7abeeb6fdb2a2543df`.
That is a separate deployment repository, not the commit ID of this GitHub repository.
Receipts and anonymous file-hash checks are in `handoff/release-evidence/`.

The initial skeleton was already committed locally; this handoff preserves that
history and adds the accumulated production work. No chat transcript is needed.
Read AGENTS.md and conventions.md, then the decisions relevant to your change.
Older numbered release reports describe historical checkpoints, not current UI.

## What exists now

| Area | Current behavior |
|---|---|
| Presentations | Caillou's Plan and Bailey v1/v2/v3. Starts in Bailey v3, night mode. URL overrides remain supported. |
| Caillou | Original-inspired layout, deliberately oversized artwork TV, bottles, patio and exterior updates. |
| Bailey | Three Pinterest-inspired authored interior mockups; normal TV sizes, detailed finishes, revised seating and clear circulation. Fruit ensembles are supported by each dining table. |
| Exterior | Photo-led patio, expanded fenced yard, shed at wooden fence with side passage, drainage/bayou area, dual-street driveway, roads, residential context and detailed full foliage. Dimensions are best-effort. |
| Doors | Original animated hinges retained. Front exterior doors and patio door start closed. Toad can open and close house doors. |
| Night | Warm interior lighting, backyard fairy lights, street/field lighting and flush porch/carport fixtures. One shadow map; extra night lights are unshadowed for cost control. |
| Lexus | Imported **2012** RX350, four opening doors, fitted brake/reverse signals, improved glazing/interior, left-side driver. Drive on roads/grass, traverse curbs, first-person/chase views. |
| Driving | WASD/arrows, Space brake, C camera, E enter/exit. Touch controls and helpers, collapsible panel. Exiting resumes walking near the current car location. |
| Toad | 0.9 m character, authored idle/walk/run clips, navigation around house and outdoors, nearby summon and persisted banish/mute. Original synthesized sounds. Cartoon articulated impacts. |
| Retaliation | Hit while driving: ragdoll recovery, fast 10 m/s chase, driver-door approach, safe player exit, short drive up to five seconds/about ten meters, park, get out, resume route. Reclaim/banish cancels. Another hit rearms. |

## Fresh clone: fastest path

1. Install Git LFS and Node.js 22.12+.
2. Clone this repository and run `git lfs pull`. GitHub's source ZIP can contain
   LFS pointer text instead of models; cloning with LFS is the supported handoff.
3. Run `npm ci --prefix web`, then `npm run web:dev` from the root.
4. Open the printed localhost URL. `npm run web:bundle` creates `web/dist/`.

The viewer is static. No secrets, API accounts, Blender installation or backend are
needed for this route. Committed delivery files are verified exports, not new authoring sources.

For the full staging path, install Python, run `npm ci` and
`python -m pip install -r requirements-dev.txt`, then:

```sh
npm run handoff:check
npm run handoff:restore
npm run web:build
npm run web:test
python -m pytest -q
```

The snapshot contains 53 observed inputs used by all current staging scripts,
including extraction metadata, native verification reports, optimized base GLBs,
supplement exports and selected texture derivatives. Hashes are in
`handoff/pipeline-manifest.json`. Restore refuses to replace a different local
export: use a fresh checkout for baseline restoration. The live `build/` folder is
still scratch output. Do not commit render caches, dependencies or old backups.

## Editable sources

| File under `source/blender/` | Purpose |
|---|---|
| `house.blend` | Production base house: three original styles, source IDs, rigged doors and botanical/PBR upgrades. Protected base. |
| `patio-photo-assets.blend` | Current independent patio/backyard supplement. |
| `house-patio-candidate.blend` | Assembled house/patio reference for inspection; not the complete current runtime scene with all variants/car/NPC. |
| `bailey_v1.blend`, `bailey_v2.blend`, `bailey_v3.blend` | Authored furniture/material supplements and placement manifests. |
| `caillou-tv.blend`, `caillou-placement.blend`, `caillou-bottles.blend`, `caillou-exterior-doors.blend` | Caillou's separate presentation components. |
| `caillou-lexus-2012.blend` | Current placed imported vehicle delivery source. |
| `lexus-2012-rigged.blend` | Imported model with rigged opening doors. |
| `lexus-driving-rig.blend` | Wheel/signal/driver-eye bindings for runtime driving. |
| `neighborhood-context.blend` | Roads, neighboring buildings, drainage, shared detailed trees, fairy/street/front fixtures. |
| `captain-toad.blend` | Retained skin and authored idle/walk/run animation clips. |
| `caillou-lexus.blend` | Superseded procedural approximation, retained for provenance. Not the live vehicle. |

The full web scene is assembled from these supplements. Opening one `.blend` does
not display every runtime feature. Runtime behaviors (navigation, driving, sounds,
night toggle, carjacking) live in JavaScript, not Blender drivers.

Blender **5.3** is pinned. Use Python **3.13** when installing matching bpy 5.3.0;
the desktop executable is sufficient for most scripts. `BLENDER_EXECUTABLE` is supported
by the discovery helper in `scripts/build/rebuild_baseline.py` (inspect it for setup).
Keep native geometry changes in Blender/scripts, export, then stage. Do not edit GLBs.

## Where to make changes

| Change | Main code/config |
|---|---|
| Viewer UI/defaults/keyboard/touch | `web/src/main.js`, `web/index.html`, `web/src/style.css` (inspect actual stylesheet import) |
| Walking and collisions | `web/src/controls.js`, `navigation.js`, placement manifests, variant colliders |
| Day/night balance | `web/src/render-lighting.js`, `config/soft-daylight.json`, `config/refined-lighting.json` |
| Native neighborhood/fixtures/trees | `scripts/blender/neighborhood_context.py`; rebuild `npm run caillou:context` |
| Bailey furniture/materials/placements | `scripts/blender/bailey_interiors.py`; rebuild `npm run caillou:bailey` |
| Patio/shed/fence | `scripts/blender/patio_photo.py`, `config/backyard-footprint.json`; see patio verification before rebuilding |
| Vehicle behavior | `web/src/driving.js`, `config/lexus-driving-rig.json`, `scripts/blender/lexus_driving_rig.py` |
| Toad movement/doors/integration | `web/src/captain-toad.js`, `toad-pace.js`, `scripts/build/prepare_captain_toad_assets.mjs` |
| Toad impacts/retaliation/sound | `toad-ragdoll.js`, `toad-carjack.js`, `toad-audio.js`, `toad-summon.js` under `web/src/` |
| Toad native rig/clips | `scripts/blender/captain_toad.py`, wrapper `scripts/build/captain_toad.py` |
| Staging/asset integrity | `scripts/build/prepare_*_assets.mjs`, `prepare_exterior_doors.mjs`, `web/src/scene.js` |
| Frame/units | `docs/conventions.md`, `core/walkthrough/units.py` |

After native neighborhood or Bailey generation, run `npm run web:build` to validate
and stage the updated exports. These generators author scripted content; running them
can replace manual edits to the corresponding supplement. The base production house
must not be replaced by historical `scene:prepare`, material/refinement or promotion
commands. Read the relevant verification report and wrapper before base-house exports;
older pipeline stages expect historical intermediate files beyond the quick staging snapshot.

## Validation and performance

Release v31: 321 Python and 77 web tests passed; 26 anonymous exact-file HTTP checks
passed. Bounded single-frame review confirmed the complete carjack cycle, restored
walking, resumed NPC walking, night front lighting and supported Bailey v3 plate.
Real-device Safari/Android performance and full integrated render qualification remain
outstanding. A desktop narrow viewport is not a physical-phone test.

This PC experienced crashes during intensive verification. Do not automatically run
full-house screenshot suites, Blender renders, concurrent renderers or stress tests.
For brief developer visual checks, localhost `?qa=1&still=1` renders a bounded 720x480
frame per action; QA buttons are localhost-only. Close QA tabs/server when finished.
For hosted delivery verification without a renderer:

```sh
node scripts/build/verify_public_delivery.mjs https://home-walkthrough-dg-2026.mellybih.chatgpt.site
```

## Publishing and ownership

GitHub is the complete source/asset handoff. There is no CI deployment or publishing
credential in this repository. The existing website belongs to the current Sites
account; access does not transfer merely by cloning GitHub. To continue updating that
URL, arrange Sites editor/owner access through that account. Alternatively deploy
`web/dist/` to the owners' preferred static host and use a new URL.

`web/.openai/hosting.json` records the current Sites project ID (not a secret).
Do not create a duplicate Site accidentally or publish to the old project without
intending to update it. The earlier Sites helper paths in logs are machine-specific;
use the Sites plugin available in the new editor, or standard static hosting.

## Licenses, references and limitations

- Original HTML is the geometry/layout authority except later explicit user changes.
  Never modify `reference/`; reference photos are included as requested.
- Read adjacent `SOURCE.md`/license files under `assets/`. Preserve `THIRD-PARTY-NOTICES.txt`.
- Captain Toad: Dola, CC BY 4.0, https://skfb.ly/pqost. This is the supplied attribution;
  it does not assert ownership of Nintendo's underlying character/IP.
- Imported Lexus: recorded Sketchfab Free Standard terms and attribution; see
  `assets/models/source/lexus-2012/`. Do not assume all models are CC0.
- Licensed textures and derivative assets retain their own terms. No blanket public
  domain claim is made. Public GitHub visibility is explicitly requested by the user.
- Outdoor GIS/imagery interpretation and dimensions are approximate. This is a mock-up,
  not architectural plans, a boundary survey or an accurate driving simulator.
- Some historic docs mention Caillou-only UI, older chair placements, old tree blobs,
  or the 2021 approximation. Current decisions and the v31 assets supersede those.

## Suggested first prompt for Claude

> Read CLAUDE.md, AGENTS.md and docs/HANDOFF.md. Confirm Git LFS assets are present.
> Start the current viewer using the committed web assets without rebuilding Blender.
> Summarize the current four presentations and source files. Preserve the current
> layout and low-load testing constraints. Ask us what we want changed next.


GitHub handoff verification: isolated clean-folder restoration rebuilt all 27 static output files byte-for-byte identical to the handoff bundle. Installed lockfile dependencies were reused; no existing build inputs were reused. Executable bundle and scene assets match Sites v31; duplicate license-credit lines were cleaned up and staging is now idempotent. Evidence: `handoff/release-evidence/clean-build.json`.

A second check built from exact committed Git content and materialized LFS objects, with an empty build folder: all 53 inputs restored and the full build passed. Evidence: `handoff/release-evidence/committed-build.json`. Git normalizes text to LF; this is expected.
