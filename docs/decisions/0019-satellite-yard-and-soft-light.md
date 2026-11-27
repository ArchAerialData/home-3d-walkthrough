# 0019 — Satellite-informed fenced yard and gentler daylight

The user identified the house in their open Google Earth tab and explicitly
requested correcting the undersized backyard/fence footprint and harsh lighting.
This authorizes changing the Caillou patio supplement's perimeter and the shared
daylight presentation; original house geometry and furniture remain unchanged.

In-app Google Earth ruler observations on 2026-11-26 (imagery 2023-09-11):
rear wall to visible rear fence 9.51 m; rear boundary 15.85 m; long side return
28.54 m. Endpoints were selected visually on the visible roof/wall and fence
lines. Tree cover, roof overhangs and raster registration limit accuracy. These
are approximate fence observations, not parcel or legal boundary measurements.
No map tiles, address labels or imagery are included in public delivery.

Keep the original house/deck datum and all furniture; extend the rear fence
from 6.20 m to 9.51 m outward. Rear boundary grows from 13.10 m to 15.85 m,
anchored at existing local u=-0.24 m. Add a long north-side return and short
front return. Existing ground already spans this area; no duplicate lawn mesh.
The short return is inferred from the visible side strip, approximately 3.54 m.
Shed and stored items retain their positions. Do not scale the house to imagery.
Native sources and staged collider bounds must derive from this recipe.

Gentler daylight reduces direct sun 2.0→1.15, point multiplier 1.3→0.85,
exposure .95→.90 and contact AO .45→.28; increases broad hemisphere .12→.22
and environment .65→.72 to retain shadow detail. The same source lights and one
2048px shadow map remain. Native assembled candidate receives weaker sun with
8-degree softness and reduced, broader point emitters. The original production
house source is preserved. The recipe is embedded in the editable patio source
and hash-bound during delivery. No HDR/texture rebakes or render tests.

Retain low-load execution: sequential Blender author/export/reopen only, numeric
checks, renderer-free tests and anonymous HTTP delivery verification. Visual
and physical-phone qualification remain outstanding.
