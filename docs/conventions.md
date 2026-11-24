# Conventions (binding)

These rules are what lets the Blender file, the exported `.glb`, and the web viewer agree. Change them only with a decision record in `docs/decisions/`.

## Units

- **Blender internal unit: meters**, `unit_settings.scale_length = 1.0`. glTF requires meters, so 1 Blender unit = 1 m = 1 glTF unit, with no scaling on export.
- **Display in feet** is allowed for convenience: set the scene to `system = 'IMPERIAL'`, `length_unit = 'FEET'`, `scale_length = 1.0`. Blender still stores meters internally, so this does not change exported values.
- The original HTML is in **international feet** (not US survey feet): 1 ft = **0.3048 m exactly**. Use `walkthrough.units.FT_TO_M`; never type the constant by hand.

## Axes

Three frames are involved. Always convert through `walkthrough.units`.

| Frame | +X | +Y | +Z | Handedness | Units |
|---|---|---|---|---|---|
| Original HTML (three.js scene) | North | Up | East | right | feet |
| **Blender (project standard)** | **East** | **North** | **Up** | right | meters |
| glTF / three.js viewer (after Blender export with +Y up) | East | Up | South | right | meters |

- Original HTML -> Blender: `(x, y, z)_html -> (z, x, y)_blender * 0.3048`. This is a proper rotation (determinant +1), so nothing is mirrored. Function: `walkthrough.units.html_to_blender`.
- Blender -> glTF: the stock Blender glTF exporter with "+Y Up" maps `(X, Y, Z) -> (X, Z, -Y)`. Function: `walkthrough.units.blender_to_gltf`.
- The Blender frame is chosen to match the GIS/survey ENU convention (X east, Y north, Z up) so plans and site data can be overlaid without rotation. See `decisions/0002-coordinate-frames.md`.
- **Origin:** the original HTML origin (0,0,0) maps to Blender origin. The house is not georeferenced. If a real-world position is needed later, store it as scene custom properties (`geo_crs`, `geo_origin_e`, `geo_origin_n`, `geo_rotation_deg`), never by moving the geometry far from the origin (float precision).

## Object naming

Lowercase ASCII, dot-separated segments, each segment `[a-z0-9_]+`. Validated by `walkthrough.naming.validate_name`.

| Kind | Pattern | Example |
|---|---|---|
| Room footprint | `room.<room_id>` | `room.primary_bedroom` |
| Door pivot (hinge empty) | `door.<room_id>.<n>.pivot` | `door.primary_bedroom.1.pivot` |
| Door leaf (mesh, child of pivot) | `door.<room_id>.<n>.leaf` | `door.primary_bedroom.1.leaf` |
| Door animation action / glTF clip | `door.<room_id>.<n>.open` | `door.primary_bedroom.1.open` |
| Wall | `wall.<ext\|int>.<n>` | `wall.ext.3` |
| Window | `window.<room_id>.<n>` | `window.living.2` |
| Fixture or furniture | `<category>.<room_id>.<item>[.<n>]` | `furn.living.sofa`, `fix.kitchen.faucet` |
| Collision proxy | `col.<anything>` | `col.wall.ext.3` |
| Camera | `cam.<room_id>` | `cam.kitchen` |
| Spawn point | `spawn.<name>` | `spawn.default` |

`<room_id>` values come from `walkthrough.naming.ROOMS` (derived from the original HTML). Add new rooms there first.

Categories: `furn` (movable furniture), `fix` (fixtures: plumbing, lights, built-in appliances), `cab` (cabinetry and counters), `deco` (art, plants, small decor), `site` (outdoor: landscaping, paving, fences).

## Collections (top level in the .blend)

```
structure      floors, walls, ceilings, windows (glass + frames), trim
roof           roof, ceiling beams: hidden in dollhouse view
doors          door pivots and leaves
fixtures       cabinetry, plumbing, built-in lights and fans
style.<id>     staging furniture per designer style, one collection each
site           yard, porch, patio, carport, landscaping
rooms          invisible room footprints (export, hidden in viewer)
collision      collision proxies (export, hidden in viewer)
cameras        room cameras and spawn empties
_work          scratch: never exported
```

## Materials

- Name: `mat.<surface>[.<variant>]`, for example `mat.floor.oak`, `mat.wall.paint.cream`, `mat.tile.subway`.
- Author with Principled BSDF. Procedural nodes are fine in Blender, but every exported material must end up as image textures after baking (see `architecture.md`).
- Baked maps go to `assets/textures/baked/<material_name>/` as `basecolor.png`, `orm.png` (R=occlusion, G=roughness, B=metallic, matching glTF), `normal.png` (OpenGL convention, +Y up, which is glTF's).
- Default bake resolution 2048; 4096 for large hero surfaces (floors, feature walls). Tileable materials use a texel density target of roughly 512 px/m (about 1024 px per 2 m tile) unless a decision record says otherwise.
- Color: base color maps are sRGB; ORM and normal maps are non-color/linear.

## Animation

- Door clips: frame 0 = closed, frame 30 = fully open, 30 fps (1.0 s). Rotation on the pivot's local Z (Blender up) only. The open angle is a custom property `open_deg` on the pivot (default 95). Sign follows the swing direction from the original HTML `leaf` data.
- One action per door, named exactly like the clip. Use "Export: actions as separate clips" so the viewer can play each door independently.
- No drivers or constraints in exported objects.
