# 0002: Coordinate frames and units

- Status: accepted
- Date: 2026-11-24

## Context

The original HTML uses feet with x = north, y = up, z = east (a three.js Y-up scene). Blender is Z-up. glTF is Y-up and requires meters.

## Decision

- The Blender project frame is **ENU: X = east, Y = north, Z = up, meters**. This matches the GIS/survey convention, so site plans or survey data can be overlaid without rotation.
- Conversion from the original: `blender = (z, x, y)_html * 0.3048`. This is a proper rotation (determinant +1), so there is no mirroring.
- Export with the Blender glTF exporter's default +Y up, giving glTF/three.js `x = east, y = up, z = south`.
- Implemented and tested in `core/walkthrough/units.py`.

## Alternatives considered

- Importing the extracted `.glb` with Blender's default Y-up -> Z-up conversion and no extra rotation would give Blender X = north, Y = west. Rejected: non-standard orientation for plan work.
- Authoring in feet (`scale_length = 0.3048`): rejected because glTF export would then need scaling and it is easy to get wrong. Feet can still be shown as display units.
