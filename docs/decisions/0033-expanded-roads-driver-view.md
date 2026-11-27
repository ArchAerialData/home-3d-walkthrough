# Expanded surroundings, driver view and compact controls

The user authorizes a slightly higher first-person driving view, expansion using
Google Earth/Maps, more lights for the new roads and drivable fields, a collapsible
driving HUD, and moving only Bailey v3's coffee table toward the sofa.

Driver eye rises from 1.28 m to 1.38 m in the separate native rig manifest.
The HUD collapses to speed, Controls, camera and exit; touch starts collapsed.
Expanding restores pedals and first-person help. Collapsing clears input/stops the
car so a hidden held pedal cannot continue accelerating.

References viewed November 26: the user's open Google Earth house/yard imagery,
and https://www.google.com/maps/search/?api=1&query=1120+Springrock+Lane+Houston.
Map observations: Springrock meets Long Branch, Pine Lake joins from the west,
a parallel residential road lies east, and detached homes/lawns flank the roads.
Earth confirms mature trees, low roofs and the rear drainage corridor. Geometry
is an authored approximation, not survey data; no Google imagery is redistributed.
The original house, driveway and existing channel remain fixed.

The native context extends roads/ground, adds eleven modest backdrop homes and
eleven trees, six street lamps and two field-edge lamps. Twelve total unshadowed
night pools (including the existing four) cover roads, yard and grass. Context
remains ten material batches, zero textures, 7,176 triangles and 549,236 bytes.
New solid footprints join walking/driving collisions; open ground is drivable
within the expanded bounds. No additional shadow maps or renderer are used.

Bailey v3 coffee-table center moves north-coordinate 2.80 m to 1.95 m, closer to
the sofa; east centering and size remain unchanged. Only v3 is regenerated using
the --only-v3 authoring option. Other layouts retain their native sources.

Review remains bounded CPU tests and single-frame localhost views; no stress
tests, continuous driving or physical-device qualification are implied.
