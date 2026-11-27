# 0005: Semantic scene organization, hidden helpers, and source-derived door rigs

Status: accepted. Date: 2026-11-24.

## Context

The unchanged import preserves 1,985 source nodes and all three layouts. Authoring
needs useful names and collections, room/collision metadata, and independently
animated existing doors without changing the authoritative source geometry.

## Decision

- Replay the seeded original in a generated copy and record builder call sites,
  source material aliases, and texture identities. Require exact equality with
  the extraction's node hierarchy, geometry arrays, transforms, material IDs,
  visibility, and variant membership before using that provenance for naming.
- Give every original object and material a semantic name while retaining its
  immutable `source_id`. Store source lines, helper, section, room, category,
  affected rooms, and collection path in metadata and embedded mapping text.
  Names identify captured components; they do not imply new geometry.
- Preserve original parent relationships except for the eleven existing mesh
  components attached to nine new door-pivot empties. Record and validate each
  exact exception and the original parent ID. Local mesh data, UVs, material
  assignments, and material graphs remain unchanged.
- Keep shared structure/site/fixtures, roof membership, and each style's contents
  in separate collection trees. Style root masks are 1, 2, and 4. The original
  kitchen `wallA` remains active only for style 0. Three Blender View Layers
  select the original arrangements.
- Add 15 hidden room footprint meshes. Preserve the original labeled rectangles
  in metadata. Add the previously unlabeled hall rectangle to `room.hall` as a
  second face, as already specified in the roadmap/source notes. This corrects
  room-label metadata only; no physical surface changes.
- Add all 62 original collision rectangles, each with its source index, exact
  horizontal bounds, visibility group, and style bitmask. Their wire boxes are
  extruded to the source eye height for authoring inspection only. Runtime
  collision semantics remain **horizontal 2-D AABBs**, with the original radius;
  no vertical obstruction or door collision behavior is invented.
- Add one camera per original area and the original `spawn.default`. Keep the
  original porch camera/spawn; other room-center cameras are navigation aids,
  not revised scene objects or promises of obstruction-free walking positions.
- Mark room/collision/camera/spawn helpers `viewer_hidden=true`, hide them from
  native rendering and viewport display, and explicitly hide them in the proof
  viewer. Door pivots use `helper_kind=door_pivot` and remain active parents.
- Rig nine existing swinging leaves, including both French-entry leaves and
  their existing glass. Hinges follow actual captured slab edges, retaining the
  small source offsets from idealized jambs. Each pivot is unparented, unit-scale,
  and rotates only on project Z. Clips run from closed frame 0 to source-open
  frame 30 at 30 fps, using the source-derived signed 90-degree angle.
- Save/export frame 30 as the default original pose. Blender 5.3 uses separate
  bound actions with `ACTIONS`/`ACTION` export and `export_current_frame=True`.
  Verify actual glTF clips at closed, midpoint, and open states, including
  independence from all unrelated source meshes.
- Keep seven closed AC/closet/pantry/bifold panels static. The source does not
  provide suitable opening/interior geometry. Keep the shower glass and the two
  existing leafless passages as supplied too.

## Verification and reproduction

`python scripts/build/prepare_scene.py` reproduces a candidate from the immutable
HTML, then checks the reopened Blender file, all exported clips, all helpers,
and 57 matched views (19 cameras × 3 layouts). `--update-source` replaces the
production file only after checks pass and retains its predecessor in `build/`.
This reconstruction command must not overwrite later manual detailing work.

Numerical checks retain the 0.1 mm tolerance and source topology/winding checks.
Additional fingerprints prove mesh-local data, UVs, material slots and shader
graphs were not edited. All 97 source canvas images remain packed and hash-checked.
The proof viewer keeps original lighting and auxiliary bump/shadow behavior; it
does not establish native Blender lighting parity or phone performance.
