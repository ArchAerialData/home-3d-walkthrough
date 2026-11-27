# 0014 — Caillou wooden exterior door leaves

Status: accepted; native/reopened and glTF validation pass, runtime/release checks in progress.
Date: 2026-11-24 (user's local date).

## User-authorized scope

The user additionally requested genuine wooden rails/stiles with a clear center
for the three existing exterior door leaves. This is a Caillou-only visual
replacement. Original house geometry and all three original layouts remain
available unchanged, and this exception does not authorize alterations to other
doors, walls, openings, dimensions or fixtures.

The authorized original source components are:

| Existing leaf | Replaced source meshes | Existing hinge/pivot |
|---|---|---|
| French entry leaf 1 | `source.mesh.000131`, `.000132` | `door.entry.1` |
| French entry leaf 2 | `source.mesh.000133`, `.000134` | `door.entry.2` |
| Patio/dining leaf | `source.mesh.000178` | `door.dining.1` |

The internal laundry leaf `source.mesh.000206` is explicitly outside this scope.
Keep every other original leaf and panel unchanged.

## Authoring and runtime contract

Author a separate Blender 5.3 supplement at
`source/blender/caillou-exterior-doors.blend`; export it through the scripted
pipeline. The supplement has six mesh parts (wood and clear center per
leaf) under three hinge groups. Preserve each original opening, exterior leaf
envelope and accepted open-pose alignment. Do not move the source pivots or
invent a new opening, handle, frame or independent door action.

Bind each supplemental group to its existing source hinge at the original open
pose. The original one-second open clips and dynamic collision logic remain
authoritative. The overlay must follow opening, closing, reset, style changes
and click/touch interaction without changing the original source components.
Original styles restore the source door visuals and hide all six new parts.

Use `overlay_id` identities rather than new `source_id` values for supplemental
mesh objects. Record and validate original-to-overlay replacement IDs, pivot
bindings, material identity, local/world transforms, saved-source/export hashes,
geometry counts and original-envelope checks. The underlying house and its
14,247,628-byte phone GLB remain unchanged.

## Acceptance and delivery

Native and fresh reopened Blender verification must precede asset staging.
Independently inspect the exported supplement, prove all three existing hinge
bindings, and exercise complete open/close cycles without collision drift.
Review matched open and closed views against the existing openings in the
in-app browser. Recheck original-layout restoration, source transforms and
anonymous served assets after publication.

This supplement is intended to publish with the clarity/depth work from
[decision 0013](0013-rendering-clarity-depth.md), but a planned version number is
not publication evidence. Exact native and release results belong in
[exterior door verification](../exterior-doors-verification.md).
