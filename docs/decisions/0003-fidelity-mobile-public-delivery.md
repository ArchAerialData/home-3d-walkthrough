# 0003: Preserve source fidelity, prioritize phones, publish through Sites

- Status: accepted
- Date: 2026-11-24
- Basis: user requirements, explicit answers about measurements and Git hosting, source inspection, and delivery recommendations from this review.
- Refines: 0001 (production source versus enduring fidelity reference); 0002's units/axes remain unchanged.

## Context

The user wants the same home and staging layouts with substantially better realism, texture resolution, detail, and lighting. They explicitly prohibit missing, new, moved, or rearranged scene objects. Most visitors will use phones. The finished viewer must be a website created/hosted through ChatGPT, publicly accessible to anyone with the link. The original controls and UI layout may be redesigned.

The source has three geometric staging variants, not just three palettes. The kitchen partition, an entry wall, furniture, finishes, and colliders differ across variants. It also includes more door panels than the original roadmap recorded, and procedural randomness changes some small geometry/textures between loads.

## Decision

### Fidelity and authoring

- The preserved HTML remains authoritative for scene identity, layout, dimensions, placements, major silhouettes, material families/palettes/patterns, and variant differences. The user confirms real-world accuracy is unverified. Blender becomes the editable production source, not permission to redesign the house.
- Extract the evaluated original geometry instead of reconstructing the house from screenshots or using generative reconstruction. Assign stable source IDs and record transforms, bounds, hierarchy, material mapping, roof/style membership, and runtime metadata. Keep an ID mapping through detailing and delivery even where batching changes render meshes.
- Never edit `reference/`. Use a scripted build copy to control randomness and extraction. Record a canonical realization and compare it visually with the live original; do not claim a newly seeded run reproduces every random leaf or texture mark in a previously loaded instance.
- Keep the seed/capture configuration and any non-regenerable capture inputs in tracked source, with licenses/provenance as applicable. Reports and extracted outputs in `build/` must remain reproducible from tracked inputs and documented commands.
- Pass numerical and matched-camera visual parity checks before materials/detail work, and repeat relevant comparisons after each stage. Include every room, exterior, all styles, walk view and dollhouse view.
- Improve bevels, surface relief, upholstery/construction detail, PBR shading, and lighting within the existing object's dimensions, placement and recognizable shape. Do not add furniture, decor, landscaping, door leaves or closet interiors, or remove source features.
- Preserve all existing door components. Rig supported swinging doors with frame 0 closed and frame 30 matching the original open pose. Use source-derived angles (90-degree magnitude for perpendicular source leaves), superseding the earlier generic 95-degree default. Initially present source-open leaves open and source-closed panels closed. Keep panels static when animation would require invented interiors. Defining a folding/sliding rig is separate from retaining its geometry.

### Assets and mobile quality

- Deliver a shared house `.glb` plus separately loaded assets for `oxblood_olive`, `teal_rust`, and `sage_sand`, coordinated by a manifest. Shared means verified identical across styles. Style assets/metadata include their structural, material and collision differences.
- Start with Oxblood & Olive, matching the original default. Load other styles on demand; switch appearance and collisions together when ready. Share common resources and release unused assets without disposing resources still in use. Avoid unnecessary texture duplication across GLBs; shared external texture files are allowed.
- Keep 2K bake masters by default and selective 4K for surfaces benefiting from them. Generate device-appropriate delivery tiers using KTX2/Basis textures and meshopt geometry compression. Preserve scene content at every quality tier.
- Use a current, pinned three.js viewer with WebGL2 as the initial rendering baseline, and touch-native navigation on phones. Keep the extraction dependency pinned separately to original three.js r128. Bundle tested loaders, decoders and workers with the site.
- Provisional targets: sustained 30 fps or better on representative phones, 60 fps where practical, and at most 15 MB transferred before the first playable view. Measure cold-load/decode time, visible triangles/draw calls, decoded texture memory and switching peaks as well. These targets are not benchmark results; refine them using real-device evidence and record changes.
- Provide loading progress, failure recovery and an informative unsupported-device fallback. Include safe-area/portrait/landscape support, touch targets of at least 44 CSS px, orbit/pinch, walk/look, accessible room navigation, and desktop keyboard/mouse controls. The original exact UI arrangement is not binding.
- Test iPhone Safari and Android Chrome on real hardware before release, as well as desktop browsers. A narrow browser screenshot is not touch/performance validation. Record tested devices and browser versions when available.
- Prefer baked static lighting plus controlled real-time effects. Optional lightmaps require explicit export/viewer integration; exporting a `.blend` does not reproduce a Cycles render. Do not bake moving-door or style-specific shadows into permanently shared surfaces.

### Hosting and source control

- Publish the static viewer through **ChatGPT Sites**, with access explicitly set to **public**, and verify anonymous use without a ChatGPT account. This is the chosen target, not a claim that publication has already occurred.
- Perform an early deployment proof after baseline extraction/import, before expensive final detailing. Verify binary asset sizes/serving, decoders/WASM/workers, paths, cache behavior and public access. A new Sites project starts private, so creation alone does not fulfill public access.
- Keep the compiled viewer portable to static hosting. No server-side renderer, database or visitor login is required for the intended experience. Verify actual Sites limits before committing to final asset partition sizes.
- Store the production source repo on **GitHub with Git LFS**, as explicitly selected by the user. Select the exact repository/account/visibility and configure the remote during setup. Public viewer access does not imply public source repository access. LFS source binaries are not the viewer's production asset CDN.

## Consequences

- Fidelity evidence is a deliverable of each pipeline stage, not an informal final check.
- Style switching requires geometry/visibility/collision metadata, not just material variants. Optimization must preserve named interactions and source identity mappings.
- The roadmap gains an early delivery proof and real-phone release gates; it no longer postpones all mobile/hosting discovery until after expensive art work.
- The structural naming contract and validator must be completed before fully validating imported content. Existing unit tests establish core helper behavior, not scene fidelity.
- Exact physical-house measurements remain unknown and are not required to start the authorized HTML-preserving upgrade.

## Implementation references checked

- [three.js KTX2Loader](https://threejs.org/docs/pages/KTX2Loader.html): Basis texture transcoding and renderer support detection.
- [glTF Transform CLI](https://gltf-transform.dev/cli): inspection, validation, KTX2 and meshopt tooling; use deliberate transforms because generic optimization can change scene structure.
- The installed Sites skill and native tool schemas support static deployment and `access_mode: public`; anonymous access and asset compatibility still require an actual deployment test.
