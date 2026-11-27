"""Source-derived door inventory and endpoint geometry, independent of Blender.

The existing open slabs are the geometric authority. Hinges sit at their actual
near-wall edges; source offsets from an ideal jamb are recorded, not corrected.
"""
from __future__ import annotations

from copy import deepcopy
import math

from walkthrough.naming import door_names
from walkthrough.units import FT_TO_M, html_to_blender
from walkthrough.validation import BASELINE_TOLERANCE_M, bounds_from_points, transform_point

SOURCE_SHA256 = "5a3f10c6d12821d60ce81d42cd3200b6ea9877d0015f65e96639126c1426493a"
CLOSED_FRAME = 0
OPEN_FRAME = 30
FPS = 30

# IDs are tied to the source hash above. The numerical anchors additionally
# prevent silently assigning an old ID to different geometry after extraction.
DOOR_DEFINITIONS = (
    dict(room="entry", number=1, leaf="source.mesh.000131", glass="source.mesh.000132", axis="x",
         at=.35, thickness=.3, opening=(15.2, 18.2), head=6.8, side=1, hinge_side="a",
         center=(15.28, 3.39, 2.05), dimensions=(.14, 6.7, 2.9), line=192),
    dict(room="entry", number=2, leaf="source.mesh.000133", glass="source.mesh.000134", axis="x",
         at=.35, thickness=.3, opening=(18.2, 21.2), head=6.8, side=1, hinge_side="b",
         center=(21.12, 3.39, 2.05), dimensions=(.14, 6.7, 2.9), line=192),
    dict(room="bedroom_3", number=1, leaf="source.mesh.000139", axis="x", at=.25,
         thickness=.5, opening=(23.9, 26.5), head=6.8, side=-1, hinge_side="a",
         center=(23.96, 3.4, -1.3), dimensions=(.12, 6.72, 2.5), line=194),
    dict(room="dining", number=1, leaf="source.mesh.000178", axis="x", at=32.25,
         thickness=.3, opening=(7.2, 10.2), head=6.8, side=-1, hinge_side="b",
         center=(10.14, 3.4, 30.6), dimensions=(.12, 6.72, 2.9), line=199),
    dict(room="laundry_storage", number=1, leaf="source.mesh.000206", axis="x", at=-10.2,
         thickness=.4, opening=(33.3, 35.9), head=6.8, side=-1, hinge_side="b",
         center=(35.84, 3.4, -11.7), dimensions=(.12, 6.72, 2.5), line=202),
    dict(room="bedroom_2", number=1, leaf="source.mesh.000256", axis="z", at=26.9,
         thickness=.4, opening=(.7, 3.3), head=6.8, side=1, hinge_side="a",
         center=(28.4, 3.4, .76), dimensions=(2.5, 6.72, .12), line=219),
    dict(room="guest_bath", number=1, leaf="source.mesh.000260", axis="z", at=26.9,
         thickness=.4, opening=(13.75, 16.05), head=6.8, side=1, hinge_side="a",
         center=(28.25, 3.4, 13.81), dimensions=(2.2, 6.72, .12), line=219),
    dict(room="bedroom_2", number=2, leaf="source.mesh.000265", axis="x", at=10.65,
         thickness=.4, opening=(31.9, 33.9), head=6.8, side=-1, hinge_side="a",
         center=(31.96, 3.4, 9.45), dimensions=(.12, 6.72, 1.9), line=220),
    dict(room="primary_bedroom", number=1, leaf="source.mesh.000274", axis="x", at=21.15,
         thickness=.4, opening=(23.85, 26.5), head=6.8, side=1, hinge_side="b",
         center=(26.44, 3.4, 22.675), dimensions=(.12, 6.72, 2.55), line=224),
)

STATIC_PANELS = (
    ("source.mesh.000293", "fix.kitchen.ac_closet_panel.1", "kitchen"),
    ("source.mesh.000294", "fix.kitchen.ac_closet_panel.2", "kitchen"),
    ("source.mesh.000300", "fix.kitchen.pantry_panel.1", "kitchen"),
    ("source.mesh.000305", "fix.primary_bedroom.bifold_panel.1", "primary_bedroom"),
    ("source.mesh.000306", "fix.primary_bedroom.bifold_panel.2", "primary_bedroom"),
    ("source.mesh.000307", "fix.primary_bedroom.bifold_panel.3", "primary_bedroom"),
    ("source.mesh.000308", "fix.primary_bedroom.bifold_panel.4", "primary_bedroom"),
)


def html_world_points(node):
    positions = node["geometry"]["positions"]
    return [transform_point(node["matrix_world"], positions[i:i + 3])
            for i in range(0, len(positions), 3)]


def rotate_html_point(point, hinge, degrees):
    """Rotate around project +Z (HTML +Y), preserving HTML feet coordinates."""
    angle = math.radians(degrees)
    c, s = math.cos(angle), math.sin(angle)
    x, y, z = (point[i] - hinge[i] for i in range(3))
    return (hinge[0] + c * x + s * z, hinge[1] + y, hinge[2] - s * x + c * z)


def endpoint_points(node, spec, fraction_open):
    """Return HTML-world vertices at a linear open fraction in [0, 1]."""
    if not 0 <= fraction_open <= 1:
        raise ValueError("door open fraction must be between zero and one")
    angle = (fraction_open - 1) * spec["open_deg"]
    return [rotate_html_point(point, spec["hinge_html"], angle) for point in html_world_points(node)]


def derive_door(definition, nodes):
    """Derive one hinge/endpoints from its captured source slab and components."""
    definition = deepcopy(definition)
    node = nodes[definition["leaf"]]
    points = html_world_points(node)
    bounds = bounds_from_points(points)
    center = tuple((bounds["min"][i] + bounds["max"][i]) / 2 for i in range(3))
    dimensions = tuple(bounds["max"][i] - bounds["min"][i] for i in range(3))
    for label, actual in (("center", center), ("dimensions", dimensions)):
        if any(abs(a - b) * FT_TO_M > 1e-4 for a, b in zip(actual, definition[label])):
            raise ValueError(f"{definition['leaf']}: source door {label} no longer matches its recorded anchor")
    axis = 0 if definition["axis"] == "x" else 2
    perpendicular = 2 if axis == 0 else 0
    hinge = list(center)
    hinge[1] = 0.0
    hinge[perpendicular] = bounds["min" if definition["side"] == 1 else "max"][perpendicular]
    along_sign = 1 if definition["hinge_side"] == "a" else -1
    open_deg = 90 * along_sign * definition["side"] * (-1 if axis == 0 else 1)
    names = door_names(definition["room"], definition["number"])
    spec = {"id": names["pivot"].removesuffix(".pivot"), "room_id": definition["room"],
            "pivot_name": names["pivot"], "clip_name": names["clip"], "open_deg": open_deg,
            "hinge_html": hinge, "hinge_blender_m": html_to_blender(tuple(hinge)),
            "source_line": definition["line"], "opening": {key: definition[key]
                for key in ("axis", "at", "thickness", "opening", "head", "hinge_side", "side")},
            "source_hinge_gap_ft": abs(hinge[perpendicular] - definition["at"]) - definition["thickness"] / 2,
            "components": []}
    for kind, source_id in (("leaf", definition["leaf"]), ("glass", definition.get("glass"))):
        if source_id is None:
            continue
        component = nodes[source_id]
        if component.get("style_id") or component.get("type") != "Mesh":
            raise ValueError(f"Door component must be a shared source mesh: {source_id}")
        name = names["leaf"] if kind == "leaf" else f"fix.entry.french_glass.{definition['number']}"
        spec["components"].append({"source_id": source_id, "name": name, "kind": kind,
                                   "open_bounds_html": bounds_from_points(endpoint_points(component, spec, 1)),
                                   "closed_bounds_html": bounds_from_points(endpoint_points(component, spec, 0))})
    closed = spec["components"][0]["closed_bounds_html"]
    lower, upper = definition["opening"]
    tolerance_ft = 1e-4 / FT_TO_M
    if closed["min"][axis] < lower - tolerance_ft or closed["max"][axis] > upper + tolerance_ft:
        raise ValueError(f"{spec['id']}: closed slab does not fit the recorded opening")
    if closed["min"][1] < -tolerance_ft or closed["max"][1] > definition["head"] + tolerance_ft:
        raise ValueError(f"{spec['id']}: closed slab exceeds the opening height")
    spec["closed_clearances_ft"] = {"hinge_or_start": closed["min"][axis] - lower,
                                     "latch_or_end": upper - closed["max"][axis],
                                     "floor": closed["min"][1], "head": definition["head"] - closed["max"][1]}
    return spec


def build_door_inventory(manifest):
    if manifest.get("source_sha256") != SOURCE_SHA256:
        raise ValueError("Door source-ID anchors require the recorded authoritative HTML hash")
    nodes = {node["source_id"]: node for node in manifest["nodes"]}
    doors = [derive_door(definition, nodes) for definition in DOOR_DEFINITIONS]
    static = []
    for source_id, name, room in STATIC_PANELS:
        if source_id not in nodes or not nodes[source_id].get("geometry"):
            raise ValueError(f"Missing existing static door panel: {source_id}")
        static.append({"source_id": source_id, "name": name, "room_id": room,
                       "state": "closed", "interactive": False,
                       "reason": "Retained static: source does not define an opening rig/interior; no geometry is invented."})
    return {"schema_version": 1, "source_sha256": SOURCE_SHA256, "frame": "html_feet", "fps": FPS,
            "tolerance_m": BASELINE_TOLERANCE_M,
            "closed_frame": CLOSED_FRAME, "open_frame": OPEN_FRAME, "default_frame": OPEN_FRAME,
            "doors": doors, "static_panels": static}


def door_overrides(inventory):
    """Source-ID semantic overrides for the organization stage."""
    result = {}
    for door in inventory["doors"]:
        for component in door["components"]:
            result[component["source_id"]] = {"name": component["name"], "room_id": door["room_id"],
                                               "category": "door", "item": component["kind"],
                                               "collection_path": "doors"}
    for panel in inventory["static_panels"]:
        result[panel["source_id"]] = {"name": panel["name"], "room_id": panel["room_id"],
                                      "category": "fix", "item": "static_door_panel", "collection_path": "doors"}
    return result
