# Rendering clarity verification

Status: implementation in progress. Version 7 remains the last verified public
release. No new publication or complete browser acceptance is claimed here.
[Decision 0013](decisions/0013-rendering-clarity-depth.md) defines this scope.

## Preserved content

The reference HTML, production house source and base phone GLB remain protected.
The accepted version-7 TV, furniture translations, hidden ottoman/cup and five
bottle placements remain the scene contract. This pass changes rendering and
texture delivery only, plus a narrowly scoped depth-order correction for verified
coplanar opening surfaces. Native geometry, UVs, dimensions, transforms, layouts,
collision membership and door clips must remain unchanged.
The subsequent wooden exterior-leaf request is a separate scoped visual overlay
under [decision 0014](decisions/0014-caillou-exterior-doors.md); its independent
checks are recorded in [exterior door verification](exterior-doors-verification.md).

## Render resolution

`web/src/render-quality.js` targets phone DPR up to 2 with a 1.6-million-pixel cap;
desktop DPR ranges from 1.25 to 2.5 with a 5-million-pixel cap. GPU texture-size
limits also apply. Very large viewports can render below DPR 1 to honor the cap.
The policy is stable across frames and updates with viewport/device resolution.
Four isolated policy tests pass, covering phone orientation/native DPR, desktop
supersampling, extreme viewport/GPU bounds and invalid inputs. Integrated
runtime/browser checks remain pending.

`render-post.js` now preserves the center sample in low-contrast regions and
blends 20% original /80% filtered color at an edge. A compressed luminance
estimate controls edge detection; ACES and sRGB conversion remain in their
existing final stage. No extra scene pass or sharpening pass is added.

For 390 × 844 at native DPR 2/3, the planned buffer is 780 × 1,688 versus
585 × 1,266 previously. Pixel count rises from 740,610 to 1,316,640 (+77.8%).
For 1280 × 720 at native DPR 1, the planned buffer is 1600 × 900 (+56.25%).
These are policy calculations. Actual compiled/browser measurements and matched
images are pending. Approximate post-target allocations are 13 bytes/pixel;
this excludes all other GPU allocations and is not measured device performance.

## Higher-detail delivery

`build/clarity/texture-staging-report.json` passes. Eight existing color families
are extracted byte-for-byte from the verified desktop GLB and applied to 40
existing material bindings. Native masters, image aspect ratio, opacity,
UV/texture transforms, samplers and material factors are checked across tiers.
The source/export hashes are:

- House source: `3f6f8f43280ed83db627ab1504c4d1e6f838756828565292fb80560cdaa52be1`.
- Unchanged phone GLB: `6358e2182d798f3d8f82dffbe7d15f84c0ec0f4a84a82b1261eb3edcf2daefc7`.
- Verified desktop GLB: `dce31aba168f347b2baec6609f8db11f922d4a217d8d16da27c479567e4b09ae`.

| Existing color family | Previous dimensions | New dimensions | Sidecar bytes |
|---|---|---|---:|
| Oak | 512 × 512 | 1024 × 1024 | 477,947 |
| Marble | 256 × 256 | 1024 × 1024 | 91,278 |
| Honey wood | 512 × 512 | 1024 × 1024 | 101,518 |
| Walnut | 512 × 512 | 1024 × 1024 | 94,619 |
| Rug | 256 × 256 | 512 × 512 | 45,580 |
| Bouclé | 256 × 256 | 512 × 512 | 38,422 |
| Weave | 256 × 256 | 512 × 512 | 40,731 |
| Botanical | 512 × 512 | 1024 × 1024 | 193,351 |

The eight sidecars add **1,083,446 response-body bytes** to the existing asset
set. Their combined encoded-size difference from the old images is 746,676
bytes, but that smaller difference is not the added download: the unchanged
phone GLB still contains its original images. Higher images replace the old
runtime bindings; release checks must confirm unreferenced low-resolution
allocations are disposed. Estimated additional RGBA+mip memory is exactly
24 MiB, giving approximately 114.417 MiB for imported house material textures.
This excludes bottles, environment, geometry, targets and driver allocations.
Actual cold public transfer and physical-phone memory/FPS remain unmeasured.

The bottle label stays at its native **408 × 822** resolution. Saved Blender
source and fresh reopen/export checks pass with lossless PNG delivery instead
of JPEG. No text is enlarged or synthesized. The supplement remains five
bottles /15 objects /6,600 triangles, sharing three meshes/materials and one image.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `source/blender/caillou-bottles.blend` | 406,515 | `0083e8a3daea04481e4ef33916153ad3994dc7d0bb553d879cfb3ccc7e784d54` |
| `build/caillou/caillou-bottles.glb` | 350,668 | `b67cb9c79ef7b1717176f70c91258a3d22ced30a46b31e6bae8208fcc7f1f39a` |

The overlay grows by 222,992 bytes from version 7. Its records are
`build/caillou/bottles.json` and `bottles-saved-report.json`; label source and
rights attribution remain under `assets/textures/source/caillou-bottles/`.

## Coplanar opening surfaces

`build/verify/depth-separation.json` passes numerical inspection of **54 original
wood trim meshes** against ten opening-wall meshes. Maximum measured plane error
is `4.661779397622468e-7 m`. The report ties these pairs to the original HTML
`wall()` opening construction. These are overlapping, same-facing planes,
not evidence that their geometry should be moved.

`web/src/render-depth-plan.json` lists the exact source IDs and material
`mat.source.000038`. Only those opaque trim assignments receive one shared
runtime material clone, with `polygonOffsetFactor=-1` and
`polygonOffsetUnits=-2`. Original materials and all textures remain retained and
shared; geometry, UVs, transforms, source memberships and colliders are unchanged.
Disabling/disposal restores original behavior. Matched browser acceptance and
fresh public verification remain pending.

## Reproduction

After reproducing the verified botanical mobile/desktop tiers and Caillou
sources, `npm run web:assets` stages base assets, supplements and the eight
clarity images. `npm run web:build` includes the same staging command before
building. Focused delivery/depth checks are:

```powershell
node --test scripts/build/prepare_clarity_assets.test.mjs
node scripts/build/verify_depth_separation.mjs
```

The combined candidate passes **321 Python tests** (`python -m pytest -q`),
**46 web tests** (`npm run web:test`), all asset-staging checks and the production
Vite build. The candidate bundle is `index-C3a1MJWW.js`. Focused web coverage
includes render budgets, image bindings/sharing, scoped depth-material handling
and hinge attachment. Full integrated browser/visual and public results remain
pending; successful compilation is not release acceptance. The focused image
staging test and numerical depth-separation verifier also pass.

## Local visual review

Matched desktop living-room and bottle views were reviewed and accepted in the
in-app browser. The screenshots are
`build/verify/clarity-local-screenshots/desktop-living-before.png`,
`desktop-living-after.png`, `desktop-bottle-before.png` and
`desktop-bottle-after.png`. The bottle label is clearer up close; its original
408 × 822 source still limits fine print. This pass does not invent higher-detail
label text or promise readability from across the room. The matched
`desktop-hall-before.png` /`desktop-hall-after.png` pair was also accepted in-app:
the conflicting white band along the wooden jamb is resolved without moving its
geometry. Phone and complete combined runtime/public acceptance remain pending.

## Version 8 publication and verification limit

Sites version 8 published successfully at `2026-11-25T03:55:28.084121Z`
(November 24 locally) at the existing public URL. Receipt:
`build/sites/clarity-publication-receipt.json`; pushed source commit
`d1482657ee3184360990ef8b1426e5ca83139fe2`; deployment
`appgdep_6b065c2b9d1c8191955276a22efa0d1e`.

`build/verify/clarity-hosted-delivery.json` passes 19 fresh anonymous HTTP checks:
the current page/bundle plus exact metadata, model, supplements, eight sidecars,
HDR, styles, worker and notices are served successfully. Checked response bodies
total 17,814,684 bytes excluding the HTML response; this is not a GPU-memory or
first-playable/performance measurement. The verifier uses sequential requests
and no browser, WebGL or Blender.

The user reported PC crashes/restarts and expressly requested publication without
intensive verification. Heavy local browser checks were stopped. Earlier matched
desktop images and unit/native/staging results above remain valid, but the full
combined browser report did not finish. Do not claim completed hosted controls,
phone emulation or physical iPhone/Android qualification for version 8. No new
renderer was opened after that instruction. The cause of the crashes is unknown.
