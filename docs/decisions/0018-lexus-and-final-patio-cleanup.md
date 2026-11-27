# 0018 — Lightweight RX350 and final stored-furniture cleanup

The user approved a project-authored lightweight white 2021 Lexus RX350
approximation with opening doors, parked in the driveway. This Caillou-only
addition is separate from the immutable house. Manufacturer dimensional targets:
4.890 m length, 1.895 m body width, 1.720 m height and 2.789 m wheelbase.
Reference: https://cdn.dealereprocess.org/cdn/brochures/lexus/2021-rx350.pdf
The modeled silhouette and trim are approximate, not factory CAD; mirrors and
trim extend the envelope. No third-party model or texture is incorporated.

`source/blender/caillou-lexus.blend` is the editable source, reproduced with
`npm run caillou:lexus`. Four independent native hinge clips export to glTF.
Doors start closed and use the existing viewer Open/Close action. The car is
street-facing at the driveway center, with a geometry-derived solid collision
footprint and moving door collision segments. Original layouts hide the car.

The user's screenshot additionally identifies the remaining stored set at the
patio right edge. Remove `site.patio.folded_recliners`, superseding decision
0017's retention of that asset. All four stored-furniture groups are now removed
from the supplement, assembled patio candidate and delivery. Other patio
geometry must remain byte-for-byte equivalent in decoded export attributes.

Preserve the low-load constraint: no renders or browser stress suites. Validate
saved Blender source, exported animations/geometry, pure Node interaction logic,
build and sequential anonymous hosted asset hashes. Physical-phone and visual
render acceptance remain outstanding.
