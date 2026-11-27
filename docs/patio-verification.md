# Photo-led patio / backyard Blender candidate

Version 13 relocates the shed to the wooden side fence, removes chain-link and
adds a clear left walkway. Current 43 groups / 64,264 triangles, 117 delivery
meshes / 4,131,448 bytes; see `docs/shed-car-revision-verification.md`.

Current checkpoint: version 12 expands the fenced yard using in-app satellite
ruler estimates and softens daylight (decision 0019). Current native inventory
43 groups / 65,128 triangles, delivery 117 meshes / 4,149,396 bytes. See
`docs/yard-lighting-verification.md`. Earlier counts below are historical.

## Final stored-set removal (2026-11-26)

Decision 0018 removes the remaining right-side `site.patio.folded_recliners`
identified by the user's screenshot. The final inventory is 41 native groups,
115 delivery meshes, 64,600 triangles, 35 patio colliders and 4,109,396 bytes.
All 460 retained accessors and material records remain exact. The native patio
and assembled house candidate both contain the removal. See
`docs/lexus-verification.md` for the combined car/cleanup release. The version-10
retention statement and counts below are historical and superseded.

## Stored furniture removal (2026-11-26)

Decision 0017 removes both folding-chair stacks beside the patio door and the
folded tables leaning against the lounge furniture, from the saved native patio,
assembled house candidate, delivery asset and collision list. Other objects,
including separate folded recliners, remain unchanged. Current native inventory:
42 groups / 64,960 triangles; web: 117 meshes, 36 colliders and 4,121,760 bytes.
`build/patio/removal-verification.json` proves exact retained attribute/index
bytes (468 accessors) and materials against the preceding export. Native/reopened,
GLB, two targeted renderer-free web tests and 321 Python tests pass. Earlier
45-group/124-mesh counts and hashes below describe the prior checkpoint.
Published as Sites version 10 at `2026-11-26T23:41:48.617086Z`, commit
`de5efdb4cedc1f839f90070ab373892d974fe8e2`. Receipt:
`build/sites/patio-storage-removal-publication-receipt.json`. Fresh anonymous
HTTP verification passes 20 exact file/hash checks (21,946,591 checked bytes) in
`build/verify/patio-hosted-delivery.json`, including the updated metadata/GLB.

## Caillou web integration (2026-11-26)

The subsequent user request authorizes integration/publication under decision
0016. `npm run patio:export` derives a smaller overlay from the saved Blender
source, without modifying it. `npm run web:build` validates and stages it after
the existing Caillou assets. Native source/candidate records below remain valid.

Delivery contains 124 single-material meshes, the same 45 asset groups and
75,688 triangles; 256px maps and a 512px tabletop reduce the overlay to
4,339,240 bytes after exact buffer deduplication. All eight original replacement
IDs remain retained in the base. The original Caillou wooden patio leaf is hidden
in favor of the orange/glass leaf; the two French doors are retained. Native
hinge binding is reproduced by the runtime overlay rig system. Canopy visibility
follows walk/orbit mode. 39 geometry-derived furniture/site/post colliders are
scoped to Caillou and restore with original presentation selection.

Renderer-free tests parse the actual GLB with Three.js, check strict overlay
identities/materials, verify hinge binding and motion, and check sofa collision
and safe room-selection destinations. Image resources are stubbed for this test;
it does not test texture decoding, WebGL or visual fidelity. No heavy browser,
Blender rendering, stress tests or physical-phone checks are authorized here.
Publication and anonymous delivery receipt are recorded after deployment below.

**Published as Sites version 9:** deployment succeeded at
`2026-11-26T23:38:03.421229Z` (November 26, 5:38 PM America/Chicago), preserving
public access at https://home-walkthrough-dg-2026.mellybih.chatgpt.site .
Source commit `b350363cb57fc24e88adc7efdf5a1ded4de6178e` is bound to the saved
version/archive in `build/sites/patio-publication-receipt.json`. Fresh anonymous
sequential delivery checks pass all 20 requests with exact local/served hashes,
including the new patio GLB, metadata and JS bundle, in
`build/verify/patio-hosted-delivery.json`. Checked file bytes total 22,164,740;
this is not a first-playable or GPU-memory measurement. 39 renderer-free web
tests and 321 Python tests pass. Browser controls/visual and real-phone
qualification remain unperformed for this release, per the execution constraint.

The following deliverable sizes and candidate-only statements describe the
native checkpoint before this authorized integration; the web release above is
the current publication state.

Authored 2026-11-26 under decision 0015. All eight supplied HEIC files were
reviewed individually at 1600px as well as on a contact sheet. User accepted
best-effort dimensions rather than providing a measured scale reference.

## Deliverables

- `source/blender/house-patio-candidate.blend`: complete house with photo-led patio.
- `source/blender/patio-photo-assets.blend`: separately editable outdoor assets.
- `build/patio/patio-photo-assets.glb`: independent static supplement export.
- `build/patio/placement-diagram.png`: lightweight geometry/placement diagram.
  It omits the canopy and back fence for visibility, does not sample texture
  images, and is not a photorealistic render or visual acceptance evidence.

45 semantic mesh groups contain 75,688 triangles and 17 packed texture images.
The independent GLB is 8,778,164 bytes. Native asset file is 7,063,635 bytes;
assembled candidate is 276,582,910 bytes. The GLB is an authoring export, not an
optimized mobile delivery asset. It adds no viewer integration or publication.
Existing Caillou runtime supplements remain separate; this is an assembly of the
production house source with the patio, not a new Caillou website release.

## Photo inventory and interpretation

| Reference | Observed content modeled |
|---|---|
| IMG_0550 | Square metal high table, four sling stools, three reflective vases with flowers, dark bin, deck boards, horizontal timber fence/gate, hose and garden rack, canopy post/gutter |
| IMG_0551 | Draped pellet grill with chimney silhouette and wheels, block screen, white folding chairs |
| IMG_0552 | Three-cushion metal-framed sofa, wall TV and cable, folding-chair stack, clear shell chair, plaid rug, timber coffee table |
| IMG_0553 | Two lounge chairs with pillows, folded tables/recliners, cooler with simplified decals and draped cloth, lantern, small ceramic cup/object and paper, orange glazed patio door |
| IMG_0554 | Circular blue/yellow patterned table, six woven chairs, AC condenser, shed with trim/hinges/shingles, chain-link fence |
| IMG_0555 | Overall lounge arrangement, spare sling chair, utility meter/panel, vertical siding detail and canopy |
| IMG_0556 | Large covered grill, console, hose/garden items, lounge relationships, canopy ribbing and supports |
| IMG_0557 | Reverse layout, console with stored perforated board and small items, utility conduits, security fixture, dining/shed relationship |

Original deck dimensions anchor scale: 39.6 × 12 ft total, 27 ft covered.
Furniture sizes, lateral spacing, fence offsets, shed depth/backside, stack
counts (two groups of five folding chairs, three folded tables and three folded
recliners), and hidden construction are inferred. No surveyed 1:1 claim is made.
Fine logos, handwriting, cooler decal artwork, floral species and fabric folds
are approximated. Distant neighboring buildings and tree silhouettes visible
beyond the property are not reconstructed. Existing house openings and window
proportions remain the original HTML geometry. These are explicit limits of
this best-effort candidate, not assertions that every pixel has been matched.

The tabletop retains a photo-derived pattern from IMG_0554 through approximate
ellipse rectification. Lighting and some perspective remain in the image; it is
not a de-lit scan. Other maps are project-authored approximations. See
`assets/textures/baked/patio/SOURCE.md`. All maps are packed into the supplement.

## Preservation and binding

The assembled copy retains all original source geometry, stored transforms and
parents. Eight originals are hidden only in that copy: deck slabs `.000106`,
`.000107`, roof `.000022`, posts `.000314`–`.000317`, and patio leaf `.000178`.
The orange/glass replacement follows `door.dining.1.pivot`, bound at frame 30.
It keeps the original open pose rather than imposing the photos' closed pose.
The independent supplement export is static; native hinge animation is present
in the assembled candidate. No original interior or source door clip is edited.

Production `house.blend` SHA-256 remains
`3f6f8f43280ed83db627ab1504c4d1e6f838756828565292fb80560cdaa52be1`.
Candidate SHA-256:
`ff552b45fb013a4c0f3a4828ebf9b9f8a96f91ef90d47c128d4c5a282b000f49`.
Current exact source/export/photo identities are in `build/patio/report.json`,
`assembly.json` and `protected-files.json`.

## Validation scope

The repository Python suite passes: **321 tests** (2026-11-26).

- Sequential Blender 5.3 save/reopen checks pass for the supplement and assembly.
- Native inventory, geometry, stored transforms/parents, UV presence, finite
  coordinates, packed images and absence of unbaked modifiers/constraints pass.
- Independent GLB parsing checks all 45 names, triangle counts, valid indices,
  UV presence, embedded images, identity node transforms and converted bounds.
  Maximum bound discrepancy is 0.000000637 m (float32 conversion).
- `build/patio/assembly-reopened.json` records the native hinge endpoint/midpoint
  checks and layer inclusion; `glb-verification.json` records export checks.
- Protected-file hashes cover the original house, four previous supplements and
  all eight original HEICs. None were changed.
- No Blender renders, GPU/browser suites, stress tests, physical-phone tests or
  hosted acceptance were run. Full visual comparison and mobile qualification
  remain unperformed. Native checks do not imply visual acceptance.

An initial checker compared Blender's lazy evaluated world-matrix cache and
failed after reopening hidden originals. The checker now compares stored basis,
parent-inverse and parent identity plus geometry, without relaxing tolerances.
An initial duplicate leaf face was removed before final export. Bouquet detail
was reduced from over 111k triangles to a smaller mobile-conscious construction.

## Acronis interruption

Acronis flagged `patio_textures.py` while it rewrote generated PNGs. The process
was stopped and original-photo/production hashes rechecked unchanged. The user
confirmed all affected paths were patio textures, clicked Ignore and explicitly
authorized finishing. Texture generation now avoids writing byte-identical maps.
No security settings or broad Python exclusions were changed.

## Reproduce

From the repository root, install normal `requirements-dev.txt` dependencies and
the pinned Blender 5.3 executable. Only HEIC decoding uses a separate environment:

```powershell
python -m venv build/patio/.venv
build/patio/.venv/Scripts/python -m pip install -r requirements-patio-review.txt
build/patio/.venv/Scripts/python scripts/build/review_patio_photos.py
python scripts/build/patio_textures.py
python scripts/build/patio_photo.py
python scripts/build/verify_patio_glb.py
python scripts/build/patio_schematic.py
```

On Linux use `build/patio/.venv/bin/python` for the first two environment-specific
commands. Blender can be supplied using `--blender` or `BLENDER_EXECUTABLE`.
The builder runs four background stages sequentially with two threads and no
rendering. `--stage verify` and `--stage verify-assembly` only reopen/check saved
files. Rebuilds overwrite only the named patio candidate outputs, never production.
