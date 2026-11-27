# 0012 — Caillou-only furniture and bottle revision

Status: accepted and published as version 7; anonymous hosted verification passed.
Date: 2026-11-24 (user's local date).

Native checkpoint: furniture and bottle saved-state checks plus independent
staging pass. The implementation binds 15 translated source meshes, hidden
ottoman/cup, and five bottles (one cup replacement and four additions).
The bottle supplement has 15 objects /6,600 triangles and shares three mesh
datablocks, three materials and one image. All 14 local browser checks pass with
seven screenshots and zero errors; matched seating and bottle views are accepted
in-app. Version 7 is published; all 13 anonymous hosted checks and public in-app
review pass. Exact artifact identities are in the
verification record.

## User-authorized change

After the version-6 Caillou-only publication, the user requested removing the
green round ottoman, moving the chair, floor lamp and round table left toward
the sofa, replacing the cup with a Smirnoff Ice bottle, and adding a few hidden
bottles. The supplied views guide this arrangement. This is a specific exception
to original-scene fidelity, confined to Caillou's Plan.

The new chair placement supersedes decision 0011's Caillou chair translation.
The existing oversized TV and centered long media console retain their accepted
placement. This decision does not authorize other furniture changes, changes
to any original staging layout, or changes to the house geometry/materials.

## Asset and runtime boundary

Keep `source/blender/house.blend`, the botanical base GLB and the original
numeric style identities `0`/`1`/`2` unchanged. Preserve the temporary
`presentations.singleDisplay=true` restriction; clearing it must restore the
original choices with original visibility, transforms and collision lists.

Author the additions and placement records in separate Blender 5.3 supplements.
Reuse existing furniture geometry and materials for translations. Record final
world translations relative to the immutable imported base, not relative to a
previously translated presentation. Enumerate affected roots and all source
mesh descendants, then verify native and exported/current bounds. Keep removed
or replaced original objects in the base asset and hide them only in Caillou.

Distinguish three explicit inventories: removal-only source objects, replaced
source objects with corresponding overlay objects, and additive overlay
objects. Added bottles receive unique overlay identities and no original
`source_id`. The final bottle count, placements and supplemental mesh/material
inventory must be recorded from checked artifacts. “A few” is not permission
for an open-ended set of additions.

Exclude moved or hidden source components from static batches. Apply placement
records idempotently in world coordinates through the original parent matrices.
Restore exact base local matrices for original layouts. Audit actual original
colliders before declaring collision changes; derive any replacement/additional
footprint from the authored geometry, and never fabricate a source collider
index. Both scene diagnostics and navigation must report the same active plan.

The bottle should be recognizable as the requested Smirnoff Ice product.
Record source/copyright or license provenance for any external label imagery;
do not describe branded artwork as CC0 without evidence. Reuse compact shared
materials and textures and include all additions in phone budgets.

## Acceptance and publication

Bind saved native supplements, export files, placement/configuration records
and staged metadata by hashes. Verify that only the declared Caillou objects
are removed/replaced/translated/added, with unaffected source geometry,
materials, transforms, doors and style membership preserved. Check changed
furniture clearance, bottle support/placement and collision consistency.

Verify default and reset framing, room/walk/orbit controls, source restoration
with the single-display lock disabled, and desktop/phone-sized views. Review
the requested arrangement against the supplied views and the original scene
in the in-app browser. Report supplemental triangles/draw calls, imported
texture allocations and cold transfer with their measurement scope; desktop
emulation does not qualify real iPhone Safari or Android Chrome performance.

The new candidate passed local checks and published as version 7; fresh
anonymous asset/control verification at the existing URL also passes.
Do not carry prior hashes or passing counts
forward as evidence for this revision. Final identities and results belong in
[Caillou verification](../caillou-verification.md).
