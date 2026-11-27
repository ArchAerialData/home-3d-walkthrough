# Source and repository inspection - 2026-11-24

## Scope and evidence

Reviewed the tracked documentation, agent instructions, Python helpers/tests, environment checker, requirements/configuration, and the preserved original HTML. Inspected the user's [Claude artifact](https://claude.ai/artifact/EE3mdKqFr9u8XTLHGKE3Vm) in the in-app browser: porch/entry walk view and dollhouse layouts for Oxblood & Olive, Teal & Rust, and Sage & Sand. Also inspected a 390 x 844 viewport, then restored the browser size and original style/mode.

The live embedded artifact identifies version `1795550896-d0da`, matching the provenance recorded in `reference/README.md`. This identifies the version; it is not a byte-for-byte comparison of the live page and local file. Local source SHA-256 at inspection: `5A3F10C6D12821D60CE81D42CD3200B6EA9877D0015F65E96639126C1426493A` (local file bytes; future cross-platform provenance should also record line-ending normalization).

The mobile viewport check is a layout observation only. Claude's sharing-tip overlay obscured part of the controls, and the desktop input environment still displayed keyboard guidance. No real phone performance, mobile touch behavior, room-by-room visual parity, or finished-model comparison has been tested yet.

## Current implementation and environment

| Item | Observed state |
|---|---|
| Python foundation | Units/coordinate conversion, naming, path helpers, environment checker |
| Tests | `python -m pytest`: 33 passed |
| Python | 3.13.5 |
| Blender | Desktop executable reports 5.3.0; not on PATH; an older installation also exists |
| Optional pip `bpy` | Not installed in the active Python; desktop Blender can run scripts directly |
| Node | 22.18.0 |
| Git / Git LFS | 2.51.0 / 3.7.0 |
| Git remote | None configured; user selected GitHub + Git LFS |
| Assets/viewer | No `.blend`, extraction/bake/export implementation, Node manifest or viewer app yet |
| Public website | Not created or published; ChatGPT Sites selected |

The pinned Blender version matches the actual desktop executable. The optional PyPI wheel/platform matrix in `requirements-blender.txt` was not independently verified in this review. No Blender connector/skill is exposed in this session; the installed executable is available for direct scripted use.

## Findings affecting the rebuild

1. **Door inventory was incomplete.** Seven `wall(...leaf...)` leaves are only part of the scene. The front French pair is built separately (HTML 190-192); there are two AC closet panels, a pantry panel, and four primary closet bifold panels (230-238). Preserve all. Some closed panels back onto solid blocks; animating them must not invent interiors. The source's cased/open passages remain leafless.
2. **Styles change structure and layout.** `wallA` is visible only in the first style; Teal adds an entry TV wall. Furniture, finishes and colliders also vary (HTML 434-500). Separate style downloads need these differences, not just color changes.
3. **Randomness prevents naive repeatability.** The source randomizes textures/art and plant/vase details (59-101, 353-394). Freeze and record a canonical evaluated realization before enhancement; a new seeded run is not an exact capture of an earlier unseeded browser instance.
4. **A mesh export is incomplete.** Hidden styles, sprites, collision arrays, camera settings, runtime fan motion and `roofG` membership need explicit capture. `roofG` includes fans/lights as well as roof/ceilings. Preserve material repeats/UVs and replace unsupported bump behavior with validated maps.
5. **Coordinate import needs an end-to-end check.** Stock glTF import already performs an axis conversion. Validate the whole HTML-to-extracted-glTF-to-Blender chain against the pure helpers, avoiding a double rotation or scale conversion.
6. **Naming validation is not ready for the full scene.** Current patterns lack floor/ceiling/roof/trim categories and require a room for `site` items. Also `classify()` uses regex `.match()` with `$`, accepting a final newline (e.g. `room.living\n`). Record and resolve these with tests before Phase 2; no production code was changed during this inspection.
7. **Docs needed stronger authority rules.** The original text allowed Blender to replace the reference and contemplated adding door leaves. That would undermine the requested preservation. Decision 0003 makes the HTML an enduring fidelity reference and allows UI redesign separately.

Detailed source evidence is in [source-scene-notes.md](source-scene-notes.md). The original HTML is untouched.

## Resolved roadmap questions

| Question | Answer |
|---|---|
| One asset or separate styles? | Shared house plus on-demand per-style assets/manifest; preserve all layout variants. |
| Are real measurements verified? | No. User explicitly selected the HTML as authoritative, with real-world accuracy unverified. |
| Where is the public viewer hosted? | ChatGPT Sites, public anonymous access, static viewer. Validate with an early deployment proof. |
| Source Git host? | GitHub + Git LFS, explicitly selected; exact remote still to configure. |
| Phones or desktop first? | Phones first, with desktop support. Real iPhone Safari and Android Chrome checks before release. |

## Next implementation milestone

Capture and extract the original with a complete source manifest and deterministic baseline, import into Blender 5.3 without changing scene content, and prove fidelity numerically and through matched browser views. Then run a small public viewer/asset delivery proof. Higher-resolution materials and detailed geometry follow these checkpoints.

The review updates documentation and decisions only. It does not claim to have created the improved model, configured GitHub, or deployed a site.
