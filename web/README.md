# Home viewer

A full-screen, phone-first three.js viewer for the verified Blender export. The
compact interface provides Explore / Orbit, room navigation, all three original
layouts, existing swinging doors, help, reset, and a shareable room/layout link.

The current public presentation is **Caillou's Plan**: Oxblood & Olive with a
separately authored, 1.70× TV overlay showing official GTA VI artwork. Its
TV-facing start view matches the requested view; portrait phones retain
horizontal framing. The green chair is moved three feet backward toward the
window, with a matching walking boundary. The console was verified centered
under the TV. The supplemental GLB is 253,700 bytes; chair geometry/materials
are reused from the unchanged base house GLB through a Blender-authored transform.

The temporary `singleDisplay:true` setting hides the layout selector and makes
all older layout links open Caillou. Set it to false in `config/caillou-plan.json`
and rebuild to restore the four-choice interface and original numeric layout
links 0/1/2. All original layouts, TVs and chair positions remain saved.

The published version-7 revision removes the green ottoman, moves its
chair/lamp/round table toward the sofa and replaces the cup with a Smirnoff Ice
bottle plus four hidden bottles. Furniture/bottle native/reopened, independent
staging, 14 local and 13 anonymous hosted checks pass. Base house geometry and original layouts
remain unchanged.

The next rendering-clarity candidate is in progress. It uses a stable phone
resolution ceiling of 2 DPR /1.6 million pixels and desktop 1.25–2.5 DPR /5
million pixels, also respecting GPU texture-size limits. Contrast-aware FXAA
retains fine texture detail, and anisotropy is capped at 8/device support.
Selected native higher-resolution color images, lossless native-sized bottle
labels and a scoped coplanar-surface depth correction are under validation.
See [clarity verification](../docs/clarity-verification.md); this is not yet a
new published-release claim.
The pending release also includes a separate Caillou supplement for three
wooden exterior leaves with clear centers. It binds existing hinges and retains
their original opening animations and collision geometry. No internal leaf or
original layout is changed; see
[exterior door verification](../docs/exterior-doors-verification.md).

`npm run caillou` reproduces all four supplements (TV, furniture placement,
bottles and exterior doors) before staging. To rebuild just the bottles after the placement is
available, run `npm run caillou:bottles`. Add `-- --verify-existing` to that
command or `npm run caillou:placement` to validate the saved supplement without
rebuilding it. The bottle's main placement uses the moved-table support record.
`npm run caillou:doors` rebuilds/checks only the exterior-door supplement;
`npm run caillou:doors -- --verify-existing` rechecks its saved source/export.
`npm run web:assets` validates and stages the botanical base, Caillou assets,
higher-resolution image sidecars and exterior doors in that order.

From the repository root:

```sh
npm --prefix web ci
npm run caillou
npm run web:assets
npm run web:dev
```

Open the printed localhost URL. To create the portable static build:

```sh
npm run web:build
npm run web:test
node scripts/build/verify_caillou_viewer.mjs
```

The verification command expects the local viewer server on port 4175. It checks
declared presentation changes, original-layout restoration and navigation at
desktop and touch viewport sizes, writing `build/verify/caillou-furniture-local.json`.
Pass the public URL to create the separate `caillou-furniture-hosted.json` report
after publication. These are
browser checks; physical iPhone Safari and Android Chrome performance checks are
still required.

## Production source and delivery

Geometry, textures, materials and clips come from the verified Blender source.
The botanical source passed native, export and browser checks and was promoted to
`source/blender/house.blend`. `npm run export:botanical` reproduces its delivery assets.
`scripts/build/prepare_web_assets.mjs` checks and copies the verified phone GLB
and daylight HDR without modifying either file. It also produces a compact
runtime manifest from the captured source inventory. Run the asset stage again
after a validated export.

The botanical delivery is 14,247,628 bytes (14.25 MB). It replaces the original
foliage blobs with 6,296 curved leaves and connected branches on one tree and
nine houseplants. The authorized 96 mesh changes preserve source identities,
transforms, plant envelopes, pots and all three layouts; the other 1,690 source
meshes remain exact. Lossless binary storage deduplication preserves the new
geometry/UV arrays, images, animations and source identities. The 41,645,812-byte
desktop texture tier also passes export checks, but the public viewer uses the
phone asset on both screen sizes with all three layouts.

At the historical botanical-only checkpoint, thirteen browser checks and
16 comparison screenshots passed with no browser
errors. Imported material textures estimate 90.416 MiB across 113 allocation
groups, excluding environment, geometry, render targets and driver overhead.
These measurements predate the Caillou supplements and are not current totals.
A fresh local preview transferred 14.607 MB in measured page responses. Emulated
phone main rendering used 46 calls in the living view and 123 in the tree closeup,
plus two fullscreen passes. These are browser counters, not real-phone FPS or
mobile-network measurements. Physical iPhone Safari and Android Chrome checks
remain outstanding. See [the botanical verification record](../docs/botanical-verification.md)
for hashes, numerical checks and actual release status.

Runtime batches reduce draw calls without changing
source geometry or style membership. Lazy per-layout delivery and compressed
GPU textures remain future pipeline work. Version 7 capped phone DPR at 1.5;
the clarity candidate's bounded higher-resolution policy is described above.
advanced rendering settings are automatic rather than a visible settings bar.

The production viewer uses three.js 0.187.0 with native glTF texture transforms.
The original extraction/QA toolchain remains on its separate r128 dependency.

## Sites publishing

`web/.openai/hosting.json` retains this Site's registered identity. Do not create
another Site for updates. After a successful build and verification:

```sh
npm run web:stage
```

This stages a separate Site checkout at `build/sites/home-viewer`, including the
built `dist/` directory and the exact viewer source/assets. Use the Sites plugin
source helper to push/package that checkout, then save and deploy the returned
source commit and archive. Credentials are passed through helper stdin only.
This does not stage, commit, push, or change the Blender authoring repository.

The Site audience is public by the user's request. Publication state and the
literal deployment URL are recorded in `docs/viewer-verification.md` after the
Sites result is available. An expected URL alone is not publication evidence.
