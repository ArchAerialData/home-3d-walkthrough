# Bailey interior mockups



Native source/report pairs: `source/blender/bailey_v1.blend` / `build/bailey/bailey_v1.json`, similarly v2 and v3. Each supplement contains new furniture/lighting geometry, packed original procedural finish maps and native material/collider manifests. Decision 0024 lists the inspected Pinterest sections and design intent.



- Bailey v1: Walnut & Olive � Pinterest-inspired interior mockup; 14,556 triangles, 36 mesh batches/carriers, 1,442,728 bytes, 106 original material bindings.

- Bailey v2: Burgundy & Blue � Pinterest-inspired interior mockup; 13,920 triangles, 38 mesh batches/carriers, 1,445,800 bytes, 106 original material bindings.

- Bailey v3: Oak & Sea Glass � Pinterest-inspired interior mockup; 12,308 triangles, 36 mesh batches/carriers, 1,357,872 bytes, 106 original material bindings.



Native save/reopen binding checks, export budgets and protected source hashes pass. Actual GLTFLoader checks verify declarations, normal-TV source visibility, no shared Caillou TV, valid material bindings, hidden swatches, and reversible variant visibility. Native finish bindings restore exact original material instances for both source meshes and render batches. Four shared exterior supplements remain single instances, including vehicle door rigs. Source furniture colliders are explicitly filtered and replaced; structural colliders remain.



52 web tests and 321 Python tests pass. A light footprint diagram was reviewed and the chaise adjusted to join the sofa without overlapping cushions. This is not full rendered visual acceptance. No full-house rendering, stress tests or real-phone qualification was performed.



Reproduction: `npm run caillou:bailey`, `npm run web:build`, `node --test web/src/bailey-delivery.test.mjs`. Native builders never render.





Published 2026-11-26 as Sites version 16, source commit `fd1e58235204c8d842db96195cc413528c2bbcc1`, at https://home-walkthrough-dg-2026.mellybih.chatgpt.site. Receipt: `build/sites/bailey-publication-receipt.json`. Fresh anonymous sequential HTTP verification passes 25 exact-file checks (`build/verify/bailey-hosted-delivery.json`). This includes all three Bailey assets, corrected vehicle and drainage context, metadata, notices and current viewer bundle.



Quality revision published as Sites version 17 (2026-11-26 local), source commit `4e8e4896a8b1e9ce1d94c43224169b23124bc10d`. Receipt: `build/sites/bailey-quality-publication-receipt.json`. Fresh anonymous sequential delivery passes 25 exact-file checks; report `build/verify/bailey-quality-hosted-delivery.json`. 54 web and 321 Python tests pass; 48 static route checks pass and all 45 room routes with actual open leaves pass in-app. Review record: `build/bailey/visual-review.json`. Preview server stopped. Physical phones remain unqualified.

- Current Bailey v1: 68,120 triangles, 6,872,556 bytes; native SHA-256 `c1ea547908c6e3da8593dd31b46ca5949a25e311f014d9e3577ebf7eae4a78d3`.

- Current Bailey v2: 55,452 triangles, 6,726,804 bytes; native SHA-256 `167b61b83356e335b1fae00e7f3be5b1593476310d2f6c35e9c1667fd4b13aca`.

- Current Bailey v3: 48,832 triangles, 7,198,760 bytes; native SHA-256 `ea739955f9b21bc53be962b2ef2047f79f4440d3823627fcd605b44e8c91f31c`.


## Wall and seat alignment (decision 0027, 2026-11-26)

Published as Sites version 19, commit `0236f2b5fa0f3898eb70456f545c508e8eefeed1`.
All three media consoles, TV frames/screens and soundbars use the actual half-wall
center (East 5.273040058 m). Sofas have a measured 3 cm back gap and share that
axis; artwork follows the sofa. Lounge chairs face their coffee tables. V2's
extra chair is removed, v3's chaise is connected to its sofa, and rugs/side tables
and lamps are regrouped without reducing material detail. Caillou/base remain protected.

Native builds, 54 web tests and 321 Python tests pass. Static clearance checks
pass; all 45 room routes with actual open door leaves pass. Sequential 720x480
in-app still views reviewed media centering and seating/entry in all three versions,
plus v1 chair orientation. No console errors. Preview server stopped. No stress
test, animation-loop review, Blender render or real-phone qualification performed.
Anonymous hosted delivery passes 25 exact-file checks in
`build/verify/bailey-alignment-hosted.json`. Publication receipt:
`build/sites/bailey-alignment-publication-receipt.json`.

## Placement polish (decision 0026, 2026-11-26)

The entry corner now forms a reading/conversation group: chair facing the sofa,
side table and lamp within reach, floor lamp behind the group, and rug aligned
under the seating. A one-metre-deep band behind the group remains free of
furniture. Round coffee tables in v2/v3 have better seat/chaise clearances; v3's
chaise has a supporting timber base and feet. The retained window bench, plant
pot and floor lamp now have collision footprints. No texture/detail downgrade.

Native sources remain separate Bailey supplements. Base house and Caillou hashes
are protected. In-app review covered the seating and entry approach in each
version, with all 45 actual-door room routes passing. Checks use sequential
720x480 single frames, no animation loop; no full-house suite or stress test.
The geometry/route checks now include an empty reserved circulation band, rather
than accepting any winding route through furniture.

Placement polish published as Sites version 18, commit `3eafa7036f686fcd286f90177999dc1a75aa589e`. Receipt: `build/sites/bailey-placement-polish-publication-receipt.json`. Fresh anonymous exact-file verification passes 25 checks (`build/verify/bailey-placement-polish-hosted.json`). 54 web tests, 321 Python tests, 54 static route/clearance checks and 45 door-inclusive room routes pass. Six seating/entry still views plus final supported-chaise view accepted. Preview stopped.

- Version-18 Bailey v1 source `46eb16e21369279acb1d7bafaecac3e0abf3f6841f542a48565ebc9f73397348`, asset `0cfddcccadfaf92531b31f286b2dceff7f836d0a1800fb357d811ab7517887ee`; 6,872,960 bytes / 68,120 triangles.

- Version-18 Bailey v2 source `2980143b485b5c81d7f85cbe15b00ad1380f169a066c3a4118f340a72fb647ba`, asset `d39b857b5305757a3b17b64ee4e7b484ebbb2921fc0eb51a36df072da13c5ca5`; 6,727,220 bytes / 55,452 triangles.

- Version-18 Bailey v3 source `ddbc3ad7946a74898b9481952ef94cf02e4458680daceaecb481aedfe96e76f4`, asset `4ce79398f78059a97da780aac077f82c7668ea3eaf89c89579e5fa954ded0f97`; 7,238,920 bytes / 50,012 triangles.

## TV-facing chair and dining clearance (decision 0028)

All three lounge chairs now face the TV screen center rather than the coffee table. Sofas move 0.45 m west away from dining, retaining the 3 cm wall gap; artwork and v3 chaise follow. TV and console remain centered on their wall. Native sources re-exported with unchanged Caillou/base guards. 54 web tests, 321 Python tests, 54 static clearance checks and 45 actual-door room routes pass. Sequential 720x480 entry/seating stills reviewed for all three versions; no console errors. Preview stopped. No heavy rendering or stress testing.

Published as Sites version 20, commit 8f1edea0c9c719b7b221590c2a2842381587a2da. Receipt: build/sites/bailey-tv-facing-publication-receipt.json. Anonymous hosted verification passes 25 exact-file checks: build/verify/bailey-tv-facing-hosted.json.

## Centered coffee tables and night mode (decision 0029)

All three coffee tables share the moved sofa's East center. V3 moves forward to clear the chaise. Native builds and 54 static route checks pass. 54 web tests include TV-facing chair, sofa/table alignment, night/day restoration and zero added shadows; 321 Python tests pass. Sequential 720x480 review covered all Bailey seating groups, nighttime backyard/street/interior, and restored daylight. All 45 actual-door room routes pass; no console errors. Two duplicate shared-endpoint bulbs were removed after review without changing light positions. Final context: 37 bulbs, two street lamps, 5,042 total context triangles, 381,972 bytes, no textures, two additional material batches. Four unshadowed pooled lights are enabled only at night. The existing indoor lights and moon/sky fill keep the house readable. Menu selection and shared-link time parameter supported. Preview stopped; no heavy render or stress tests.

Published as Sites version 21, commit d2e8b07fcc2d626d35caf7b8334deef70dfc10a3. Receipt: build/sites/night-lighting-publication-receipt.json. Anonymous HTTP delivery passes 25 exact-file checks: build/verify/night-lighting-hosted.json.

Decision 0033 follow-up moves only v3 coffee-table north-coordinate 2.80 to 1.95 m (85 cm toward sofa), keeping east centering/size. Native regenerated with --only-v3; v1/v2 not rebuilt. Authored bounds show 0.441 m sofa/table gap and 1.510 m table/media-console gap; chaise remains separate. 54 route/clearance checks pass in build/bailey/v3-coffee-routes.log; 59 web tests pass. V3 loads without browser console errors in a bounded still review; the default camera did not provide a matched table close-up, so clearance acceptance is numerical.
