# User-supplied 2012 RX350: local non-destructive door rig

Input: user-provided archive, supplied Sketchfab listing recorded alongside the
untouched GLB in `assets/models/source/lexus-2012/SOURCE.md`. Creator and Free
Standard license were retrieved from the public Sketchfab model API. The model
is a 2012 RX350, not the previously requested 2021 approximation. This work
prepares a local candidate; Sites version 13 remains unchanged.

Existing groups `fl door`, `fr door`, `rl door`, `rr door` already contain the
door skins, glass, trim, mirrors and door cards. No cutting/remeshing is needed.
Four vertical pivot empties and independent 60-degree clips were added. Frame 0
is closed and frame 30 open (30 fps). Original coordinates and scale are retained.
The source body's detailed assemblies remain intact. Hinge positions are inferred
from front lower jamb geometry; full visual/collision qualification is not claimed.

`wheel.032` and `wheel.033` are an extra tire/rim pair well ahead of the vehicle,
at original glTF z about 17.7 versus the front axle near 6.17. They remain hidden
in `_work.imported_stray_wheel` in Blender and are excluded from the GLB export.
The four fitted wheels remain present. The supplied ZIP is untouched.

Native/reopened verification proves exact fingerprints for all 108 imported mesh
datablocks, including positions, topology, UVs, corner normals and material
assignments; shader node inputs, links and image bindings also match. Maximum
closed-pose matrix error is **zero** before and after reopening. All unaffected
components remain stationary at frames 0/15/30. Evidence:
`build/imported-lexus/rig-verification.json`.

The delivered GLB has 106 meshes / 510,619 triangles / 25,412,816 bytes and four
independent clips. The 11,718-triangle difference from the supplied 522,337 is
exactly the stray wheel's removal; no retained mesh was decimated. Actual
GLTFLoader/mixer checks verify all four outward animations and stationary
unrelated meshes without a renderer. Texture decoding is stubbed for this test;
appearance/browser/physical-device checks are not claimed. Evidence:
`build/imported-lexus/export-verification.json`.

Editable source: `source/blender/lexus-2012-rigged.blend`.
Export: `build/imported-lexus/lexus-2012-rigged.glb`.
Reproduce: `python scripts/build/imported_lexus_rig.py`, then
`node scripts/build/verify_imported_lexus.mjs`. Do not automatically replace the
lightweight public car with this full-detail 25 MB asset; delivery integration
and a suitable loading strategy are separate work.

## Authorized public integration (2026-11-26)

The user subsequently requested publication. `caillou-lexus-2012.blend` places the retained rig on the driveway with the driver on the left. Native compressed delivery is 12,386,608 bytes (versus 25,427,228 uncompressed). All 106 meshes / 510,619 triangles remain; decoded attributes, world matrices, material IDs and cyclic triangle connectivity are exact. Four clips retain exact times and non-rotation values; maximum quaternion component error is 0.000021689. Reports: `build/imported-lexus/delivery.json` and `compression-verification.json`. Actual loader/mixer integration tests pass four outward doors, stationary unrelated components, driveway fit and reversible visibility. No new visual or physical-phone performance acceptance is claimed.

Rebuild delivery: `npm run caillou:lexus`, then `npm run web:build`. Original rig reconstruction remains `python scripts/build/imported_lexus_rig.py`.


Published as Sites version 14 at https://home-walkthrough-dg-2026.mellybih.chatgpt.site, source commit `21c09fbe8f1d74364bbf51b06984476bb6cf9d7c`. Receipt: `build/sites/lexus-context-publication-receipt.json`. Fresh anonymous sequential HTTP verification passes 22 exact-file checks, including both new assets, metadata, notices and viewer bundle (`build/verify/lexus-context-hosted-delivery.json`). Tests: 321 Python, 50 existing web/control tests, plus the new context integration test. No full-scene rendering, stress or physical-phone qualification was performed.


2026-11-26 correction published as Sites version 15, commit `96c7b3aea913654524bc17d53a331a6d87c959ad`. Decision 0023 corrects dielectric car/glass materials and replaces the inferred rear structure with recessed drainage terrain and a grated concrete inlet. Original patio shed remains. Receipt `build/sites/glass-drainage-publication-receipt.json`; fresh anonymous HTTP verification passes 22 checks (`build/verify/glass-drainage-hosted-delivery.json`). 321 Python and two targeted loaded-asset tests pass. No full rendering/physical-phone qualification.
