# 0017 — Remove the patio chair stacks and folded tables

2026-11-26: user requests removal of the folding chairs stacked beside the patio
door and folding tables leaning against patio furniture. Remove exactly
`site.patio.folding_chairs_left`, `site.patio.folding_chairs_right`, and
`site.patio.folding_tables` from the native patio, assembled candidate, delivery
and generated collision list. Retain the separate folded recliners and other
furniture. Apply removal after deterministic construction so other seeded details
stay exact. Base house and original layouts remain unchanged.

The revised patio has 42 authored groups, 117 web meshes and 64,960 triangles.
Compare retained native-export attribute/index bytes and materials with the
predecessor, reopen native files, run renderer-free web checks and publish through
Sites with anonymous HTTP/hash verification. No heavy rendering or stress tests.
