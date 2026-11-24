# Roadmap

Status values: `todo`, `in progress`, `done`, `blocked`. Update this file when a phase changes state.

| # | Phase | Status | Output | Notes |
|---|---|---|---|---|
| 0 | Repo skeleton, conventions, core helpers | done | this repo | |
| 1 | Extract original scene to `.glb` | todo | `build/extract/original.glb` + `scripts/build/extract_original.*` | Headless Chromium, three.js from npm (r128 to match the original), `GLTFExporter`. Tag meshes with source section (room/door/style) during extraction so Phase 2 can name them. |
| 2 | Import and organize in Blender | todo | `source/blender/house.blend` | Apply axis/unit transform, collections and names per `conventions.md`, room footprints, collision proxies. Validate names with `walkthrough.naming`. |
| 3 | Door rigs and animation | todo | pivots, leaves, `door.*.open` actions | 7 doors with leaves in the original; see `source-scene-notes.md`. Original draws all doors open; rig them closed at frame 0. |
| 4 | High-detail materials | todo | procedural `mat.*` materials | Oak plank floor, terrazzo, board-and-batten, subway/square/mosaic tile, brick, concrete, fabrics, glass, metals. |
| 5 | Finer object detail | todo | remodeled fixtures and furniture | Beveled cabinetry with doors and pulls, real faucets/fixtures, upholstered furniture, window frames with mullions, baseboards and casing. |
| 6 | Lighting and cameras | todo | sun + sky/HDRI, interior lights, `cam.*`, `spawn.default` | Need a CC0 HDRI in `assets/hdri/` with license. |
| 7 | Bake pipeline | todo | `scripts/blender/bake_materials.py`, `assets/textures/baked/` | Base color, ORM, normal; optional AO/lightmap. |
| 8 | Export and optimize | todo | `build/export/*.glb`, `build/web/*.glb` | Blender glTF exporter, then `gltf-transform` (KTX2 + meshopt). Add a validator (`gltf-validator`) and a size budget check. |
| 9 | Web viewer | todo | `web/` three.js + Vite app | Parity with original controls, then door click-to-toggle. |
| 10 | Hosting | todo | deployed static site | Host to be chosen. |

## Open questions (need the user)

1. **Staging styles:** one `.glb` with all three styles (simple, larger download) or a shared house `.glb` plus one small `.glb` per style (faster first load)?
2. **Real measurements:** is the original geometry accurate to the real house, or approximate? Are there floor plans or photos to work from for Phase 5?
3. **Hosting target:** GitHub Pages, Netlify, Cloudflare Pages, a company site, or other? Any size or privacy constraints?
4. **Git remote:** GitHub, Azure DevOps, other? (Git LFS quota depends on it.)
5. **Performance target:** must it run well on phones, or desktop first?
