# Source scene notes (original HTML)

Facts extracted from `reference/original-walkthrough/index.html` (579 lines, single file, three.js r128 from cdnjs). All values below are in the **original frame**: feet, x = north, y = up, z = east. Convert with `walkthrough.units.html_to_blender`.

## How the original is built

- No external data, models, or images. Every texture is drawn at load time on 128-512 px canvases (`TX.*`). Geometry is hard-coded coordinates.
- Code sections, in order: renderer, procedural textures, materials (`M.*`), builders (`B` box, `Cy` cylinder, `floor`, `quad`, `wall`, `ext`), site, floors, exterior walls, interior walls, ceilings/beams/roof, furniture helpers, per-room fixtures, staging (three styles), labels, light, cameras and controls.
- `wall(axis, at, a, b, t, material, openings, heightFn, opts)`: axis `'x'` = wall runs north-south (along x) at z = `at`; axis `'z'` = wall runs east-west (along z) at x = `at`. Openings `{a, b, head, sill}`; no `sill` means a door. `leaf: [side, hinge]` draws a door slab standing open; hinge `'a'` or `'b'` is which end of the opening.
- `ext(...)` builds an exterior wall as a 0.3 ft core plus a 0.2 ft board-and-batten skin.
- Roof ridge runs north-south at z = 16.3 (`RZ`). Ceiling height `H(z) = 10 - 2*|z - 16.3|/16.3`: 10 ft at the ridge, 8 ft at the front and back walls. Some wings use a flat 8 ft (`C8`).
- Everything in the `roofG` group (roof, ceilings, beams) is hidden in dollhouse view.

## Rooms (label, x range, z range)

| Room | x0 | x1 | z0 | z1 |
|---|---|---|---|---|
| Living | 0.67 | 14.4 | 0.5 | 21 |
| Entry | 14.4 | 23.5 | 0.5 | 12.8 |
| Dining | 0.67 | 11.2 | 21 | 32.1 |
| Kitchen | 14.6 | 23.3 | 13 | 32.1 |
| Hall | 23.5 | 26.9 | 12.8 | 21.2 |
| Bedroom 2 | 26.9 | 39.1 | 0.5 | 10.6 |
| Guest bath | 26.9 | 34.2 | 10.6 | 18.6 |
| Primary bath | 34.2 | 39.1 | 11.7 | 21.2 |
| Primary bedroom | 23.5 | 39.1 | 21.2 | 32.1 |
| Bedroom 3 | 23 | 39.1 | -10.4 | 0.2 |
| Laundry / storage | 31.2 | 39.1 | -27.3 | -10.4 |
| Covered porch | 9.6 | 23 | -10.4 | 0 |
| Carport | 9.6 | 31.2 | -27.3 | -10.4 |
| Covered patio | 0 | 27 | 32.6 | 44.6 |
| Uncovered patio | 27 | 39.6 | 32.6 | 44.6 |

The rectangle x 23.5-26.9, z 0.5-12.8 (the hall segment between Entry and Bedroom 2) has no label in the original, so the viewer shows "Outside" there. That's a bug in the original to fix in the new room footprints.

## Doors with a leaf (to be rigged)

All are drawn standing open in the original. Rooms are inferred by sampling 1 ft each side of the opening. Width is in feet.

| # | Wall | Opening (along wall) | Width | Hinge | Connects |
|---|---|---|---|---|---|
| 1 | z = 0.25 (runs N-S) | x 23.9-26.5 | 2.6 | a | Bedroom 3 <-> unlabeled hall segment |
| 2 | z = 32.35 exterior | x 7.2-10.2 | 3.0 | b (white leaf) | Dining <-> Covered patio |
| 3 | z = -10.2 | x 33.3-35.9 | 2.6 | b | Laundry / storage <-> Bedroom 3 |
| 4 | x = 26.9 (runs E-W) | z 0.7-3.3 | 2.6 | a | unlabeled hall segment <-> Bedroom 2 |
| 5 | x = 26.9 | z 13.75-16.05 | 2.3 | a | Hall <-> Guest bath |
| 6 | z = 10.65 | x 31.9-33.9 | 2.0 | a | Bedroom 2 <-> closet (source comment: "closet door") |
| 7 | z = 21.15 | x 23.85-26.5 | 2.65 | b | Hall <-> Primary bedroom |

Openings without a leaf include the 6 ft front entry opening (z = 0.25 exterior, x 15.2-21.2, white frame) and a cased opening on the primary bedroom west wall (x 36.4-38.7). Decide per opening whether it gets a door in the new model.

## Staging styles

Bedrooms 2 and 3 are not restyled.

| id | Name | Layout | Caption |
|---|---|---|---|
| `oxblood_olive` | Oxblood & Olive | 0 | Walls as they are. TV on the kitchen wall. |
| `teal_rust` | Teal & Rust | 1 | Kitchen wall removed. Entry wall with TV and drop zone. Sofa as a double chaise. |
| `sage_sand` | Sage & Sand | 2 | Kitchen wall removed. TV on the block wall. Sofa floats as an L. |

The removable kitchen wall is the group `wallA` (wall at x = 14.6, z 12.77-21.6, with cream paneling and an exposed drain pipe). It is visible only in layout 0 and has its own colliders. In Blender it should be its own collection (for example `structure.kitchen_wall_a`), toggled per style.

## Viewer behavior to preserve

- Walk mode: eye height 5.4 ft, collision radius 0.75 ft, speed 6 ft/s (11 with Shift), FOV 72°. WASD/arrows, pointer-lock mouse look, touch joystick on the left 45% of the screen and look-drag on the right.
- Dollhouse mode: orbit around (19.8, 0, 9), radius 25-170 ft, FOV 42°, roof hidden, room labels shown. `M` toggles modes.
- Start position (16.5, -6.5) on the covered porch, facing yaw π.
- URL params: `?v=x,z,yawDeg,pitchDeg` or `?v=doll` to set the start view, `?s=0|1|2` to pick the style.
- Ceiling fans rotate at 2.2 rad/s.
- Collision is axis-aligned boxes from walls and furniture, plus a world bound of x -60..100, z -80..90.
