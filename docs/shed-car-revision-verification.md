# Shed passage and RX350 detail revision

Decisions 0020 and 0021 authorize this combined revision. The shed translates
0.66 m toward the wooden side fence, leaving approximately 0.95 m beside the
deck. A 0.84 m concrete strip provides the clear left walkway. Chain-link mesh
and collider are removed. All other 41 patio groups retain exact mesh attributes
and material records; shed UVs/topology/materials remain exact and vertex positions
match the translation. Recomputed normals on very small roof rods differ by at
most 0.0002 after float32 translation (validated below 0.0003); unchanged groups
retain exact normals. Evidence: `build/patio/shed-verification.json`.

Patio now has 43 groups, 117 web meshes, 64,264 triangles, 36 patio colliders
and 4,131,448 delivery bytes. Native supplemental and assembled-house sources
are saved/reopened and independently export-checked. The complete passage is
tested at 0.2 m intervals against source and presentation colliders.

Car revision 2 replaces the rejected geometry with actual wheel openings,
curved hood/roof and shaped door panels, refined lamps/grille, annular tires,
split-spoke wheels and brakes, cabin/door-card details and a separate US-left
steering assembly. It has 32 meshes, 23,172 triangles, eight shared untextured
materials and a 511,048-byte delivery asset. Native left/right hinge names now
match the physical vehicle sides. Original driveway position is retained.

Native BVH tests check painted door panels against fixed painted body and wheels
at frames 0/8/15/23/30: 20 checks, zero intersections after correcting a front
pillar/jamb overlap. These are targeted panel checks, not an assertion that all
decorative surfaces are disjoint. Exported glTF tests independently verify
physical left-hand drive using nose/up vectors, outward door motion, unchanged
unrelated components and Caillou-only visibility. Four doors remain interactive.

The small CPU shape diagram was inspected for front/rear silhouette and wheel
cutouts; it is not a browser/PBR appearance test. No GPU rendering, Blender
rendering, browser suite or stress tests were used. The vehicle remains a
project-authored approximation, not factory CAD. Native/report identities are
in `build/lexus/report.json` and sources remain separately editable.

41 renderer-free web tests, 321 Python tests and production build pass. Original
house, yard boundary and version-12 soft daylight remain unchanged.

Published as Sites version 13 on November 26 at 6:10 PM America/Chicago
(`2026-11-27T00:10:50.836918Z`), source commit
`05525a8c852bd54a34e5a88513cc2d4bbfa6feec`. Receipt:
`build/sites/shed-car-publication-receipt.json`. Anonymous sequential HTTP
verification passes 21 exact delivery/hash checks over 22,473,996 bytes in
`build/verify/patio-hosted-delivery.json`. This is delivery evidence, not a
browser appearance or physical-device performance qualification.
