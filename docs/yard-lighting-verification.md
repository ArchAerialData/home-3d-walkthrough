# Satellite yard and soft daylight revision

Decision 0019 records direct ruler observations from the user's existing in-app
Google Earth view. The visible rear-wall-to-fence line measured 9.51 m (31.2 ft),
rear fence 15.85 m (52.0 ft), and side return 28.54 m (93.6 ft). Imagery is dated
2023-09-11. These are visual estimates, not surveyed property boundaries.
Reference geometry is in `config/backyard-footprint.json`; daylight adjustment
is in `config/soft-daylight.json`. The native patio file embeds both recipes.

The rear fence moved outward by 3.31 m; open lawn beyond the 3.66 m patio grows
from approximately 2.54 m to 5.85 m deep. Both existing fence groups were rebuilt
and two returns added. Existing grass already extends throughout this area.
All 39 other patio groups retain exact geometry, transforms and materials,
verified over 452 accessors in `build/patio/yard-retention.json`. House source,
car and furniture supplements are hash-protected and unchanged.

Native patio and assembled-house save/reopen checks pass. The assembly also
verifies weaker sun energy and broader sun angle; all three existing layers
and the patio-door hinge still pass. Independent GLB inventory/bounds validation
passes. Current patio: 43 groups, 117 delivery meshes, 65,128 triangles,
37 patio colliders and 4,149,396 bytes. The car adds its unchanged body collider.

Soft daylight reduces sun/direct fixtures, exposure and AO contrast and raises
ambient/hemisphere/environment fill. The renderer retains 13 existing lights,
one shadowed sun, one 2048px shadow map, and unchanged AO sample count. The
shadow camera now includes the expanded yard without adding a rendering pass.
Native source recipe and staged metadata must match exactly before packaging.

41 renderer-free web tests and 321 Python tests pass. The actual patio GLB
loads through GLTFLoader, fence bounds agree with the recipe, expanded lawn is
walkable and removed furniture stays absent. Static build passes. No browser
rendering suite, GPU render, stress test or physical-phone qualification was run.

Published as Sites version 12, November 26 at 6:01 PM America/Chicago
(`2026-11-27T00:01:33.908328Z`), source commit
`347c84d95c41b81837ac036efebd00787dc44fe6`. Receipt:
`build/sites/yard-lighting-publication-receipt.json`. Fresh anonymous sequential
HTTP verification passes 21 exact file/hash checks, covering 22,208,573 bytes,
in `build/verify/patio-hosted-delivery.json`. This verifies delivery, not rendered
appearance or phone performance.
