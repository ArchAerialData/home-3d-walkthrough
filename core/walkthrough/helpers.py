"""Non-rendered authoring/runtime helpers derived from the captured source.

Collision geometry is a display extrusion only: source movement uses horizontal
2-D rectangles and its original radius, independent of the extrusion height.
"""
from __future__ import annotations

from .naming import ROOMS
from .units import html_to_blender


def style_mask(manifest, group_id):
    if group_id is None:
        return 7
    if group_id == manifest["runtime"]["wall_a_id"]:
        return 1
    roots = {s["root_id"]: 1 << s["index"] for s in manifest["styles"]}
    if group_id not in roots:
        raise ValueError(f"Unknown collision visibility group: {group_id}")
    return roots[group_id]


def room_specs(manifest):
    ids = {label: room_id for room_id, label in ROOMS.items()}
    result = []
    for label, x0, x1, z0, z1 in manifest["runtime"]["rooms"]:
        room_id = ids[label]
        bounds = [x0, x1, z0, z1]
        footprints = [bounds]
        # Documented metadata bug only; no source surface moves or changes.
        if room_id == "hall":
            footprints.append([23.5, 26.9, 0.5, 12.8])
        vertices, faces = [], []
        for a, b, c, d in footprints:
            start = len(vertices)
            vertices.extend(html_to_blender(p) for p in ((a, 0, c), (a, 0, d), (b, 0, d), (b, 0, c)))
            faces.append(tuple(start + i for i in range(4)))
        result.append({"name": f"room.{room_id}", "room_id": room_id, "label": label,
                       "source_bounds": bounds, "footprints": footprints,
                       "vertices": vertices, "faces": faces, "active_style_mask": 7})
    if len(result) != len(ROOMS):
        raise ValueError("Source room inventory differs from the naming contract")
    return result


def collision_specs(manifest):
    result = []
    # Source has no vertical collision extent. Use its eye height as a clearly
    # documented authoring display extrusion, never as replacement collision data.
    height_ft = manifest["runtime"]["camera"]["eye"]
    for index, collider in enumerate(manifest["runtime"]["colliders"]):
        x0, x1, z0, z1 = collider["bounds"]
        if x0 > x1 or z0 > z1:
            raise ValueError(f"Inverted source collider {index}")
        corners = ((x0, 0, z0), (x0, 0, z1), (x1, 0, z1), (x1, 0, z0))
        vertices = [html_to_blender(p) for p in corners]
        vertices += [html_to_blender((x, height_ft, z)) for x, _, z in corners]
        result.append({"name": f"col.source.{index:03d}", "source_collision_index": index,
                       "source_bounds": list(collider["bounds"]),
                       "visibility_group_source_id": collider["group_id"] or "",
                       "active_style_mask": style_mask(manifest, collider["group_id"]),
                       "display_height_ft": height_ft, "vertices": vertices,
                       "faces": [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                                 (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]})
    return result
