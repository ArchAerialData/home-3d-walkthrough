"""Deterministic semantic labels for the preserved source, without geometry edits.

Source construction provenance is collected by capture_semantics.mjs. Rules refer
to that immutable HTML's lines/helpers; provenance and source hashes must agree.
Names describe source assets/components, not new inferred architectural detail.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
import re

from walkthrough.naming import ROOMS, validate_name


_HELPERS = {
    "fan": ("fix", "ceiling_fan"), "pendant": ("fix", "pendant_light"),
    "chair": ("furn", "office_chair"), "stool": ("furn", "stool"),
    "toilet": ("fix", "toilet"), "lamp": ("fix", "bedside_lamp"),
    "bed": ("furn", "bed"), "art": ("deco", "wall_art"),
    "rug": ("deco", "rug"), "sofa": ("furn", "sofa"),
    "armchair": ("furn", "armchair"), "dchair": ("furn", "dining_chair"),
    "bstool": ("furn", "bar_stool"), "setting": ("deco", "table_setting"),
    "plant": ("deco", "potted_plant"), "branches": ("deco", "vase_branches"),
    "tlamp": ("fix", "table_lamp"), "flamp": ("fix", "floor_lamp"),
    "books": ("deco", "books"), "bowl": ("deco", "bowl_contents"),
    "lov": ("furn", "modular_sofa"), "tvset": ("furn", "media_console"),
    "island": ("cab", "island"),
}

# Direct construction calls outside reusable asset helpers. Material identities
# and helper frames refine ambiguous multi-component source lines below.
_DIRECT = {
    272: ("fix", "entry_ledge"), 276: ("cab", "range_cabinet"),
    277: ("fix", "range_hood"), 278: ("cab", "upper_cabinet"),
    279: ("cab", "oven_tower"), 280: ("fix", "refrigerator"),
    281: ("cab", "sink_cabinet"), 282: ("fix", "sink_assembly"),
    283: ("cab", "upper_cabinet"), 284: ("cab", "open_shelving"),
    285: ("deco", "shelf_cup"), 286: ("cab", "peninsula"),
    288: ("surface", "kitchen_paneling"), 289: ("fix", "exposed_drain_pipe"),
    290: ("fix", "exposed_drain_pipe"), 294: ("deco", "jute_rug"),
    296: ("furn", "nightstand"), 297: ("cab", "wardrobe"),
    300: ("deco", "rug"), 301: ("cab", "navy_wardrobe"),
    302: ("cab", "wardrobe_seam"), 303: ("furn", "window_seat"),
    304: ("furn", "navy_desk"), 305: ("fix", "computer_equipment"),
    307: ("deco", "red_wall_print"), 308: ("deco", "map_wall_print"),
    309: ("cab", "navy_tall_cabinet"), 310: ("cab", "navy_wardrobe"),
    311: ("fix", "track_light"), 315: ("fix", "laundry_machine"),
    316: ("fix", "storage_appliance"), 317: ("cab", "storage_shelving"),
    318: ("fix", "hanging_rail_shelf"), 319: ("deco", "hanging_fabric"),
    324: ("surface", "guest_bath_pink_wall"), 325: ("surface", "guest_bath_pink_wall"),
    326: ("surface", "guest_bath_wallpaper"), 327: ("fix", "pink_bathtub"),
    328: ("surface", "guest_bath_tile_surround"), 329: ("fix", "shower_rod"),
    330: ("fix", "shower_head"), 331: ("deco", "hanging_robe"),
    332: ("cab", "bath_tall_cabinet"), 333: ("cab", "toilet_upper_cabinet"),
    334: ("deco", "bath_floor_container"), 335: ("deco", "cabinet_top_art"),
    336: ("cab", "vanity"), 337: ("fix", "vanity_faucet"),
    338: ("fix", "vanity_mirror"), 339: ("deco", "door_wall_art"),
    343: ("surface", "primary_bath_subway_tile"), 344: ("fix", "shower_glass"),
    346: ("cab", "vanity"), 347: ("cab", "bath_wall_cabinet"),
    435: ("surface", "living_accent_paint"), 437: ("furn", "coffee_table"),
    438: ("furn", "side_table"), 439: ("furn", "side_table"),
    441: ("furn", "window_bench"), 442: ("furn", "coffee_console"),
    443: ("deco", "console_tray"), 446: ("surface", "entry_wall_paint"),
    448: ("furn", "side_table"), 451: ("furn", "sideboard"),
    453: ("furn", "entry_drop_zone"), 454: ("furn", "entry_drop_zone"),
    457: ("furn", "coffee_table"), 458: ("furn", "sofa_console"),
    463: ("furn", "entry_console"), 464: ("fix", "entry_round_mirror"),
    468: ("furn", "dining_table"), 470: ("deco", "dining_candle"),
    471: ("deco", "dining_curtain"), 473: ("cab", "countertop"),
    475: ("deco", "kitchen_counter_accessory"), 476: ("deco", "kitchen_counter_accessory"),
    477: ("fix", "coffee_station"), 478: ("deco", "kitchen_counter_accessory"),
    482: ("surface", "primary_bedroom_accent_paint"), 485: ("furn", "bed"),
    486: ("deco", "bedding"), 487: ("deco", "bed_pillow"),
    488: ("deco", "bed_bolster"), 489: ("furn", "nightstand"),
    490: ("furn", "dresser"), 493: ("deco", "bath_accessory"),
    494: ("deco", "bath_accessory"),
}

_SECTIONS = (
    (166, 178, "site", None), (179, 186, "floors", None),
    (187, 216, "exterior_walls", None), (217, 239, "interior_walls", None),
    (240, 255, "ceilings_beams_roof", None), (271, 274, "living_fixed", "living"),
    (275, 292, "kitchen_fixed", "kitchen"), (293, 298, "bedroom_2_fixed", "bedroom_2"),
    (299, 313, "bedroom_3_fixed", "bedroom_3"), (314, 320, "laundry_fixed", "laundry_storage"),
    (321, 341, "guest_bath_fixed", "guest_bath"), (342, 348, "primary_bath_fixed", "primary_bath"),
    (349, 351, "primary_bedroom_fixed", "primary_bedroom"),
    (434, 460, "staging_living", "living"), (461, 465, "staging_entry", "entry"),
    (466, 471, "staging_dining", "dining"), (472, 478, "staging_kitchen", "kitchen"),
    (479, 480, "staging_hall", "hall"), (481, 491, "staging_primary_bedroom", "primary_bedroom"),
    (493, 493, "staging_primary_bath", "primary_bath"),
    (494, 494, "staging_guest_bath", "guest_bath"),
    (495, 495, "staging_laundry", "laundry_storage"),
    (505, 510, "room_labels", None), (512, 519, "lighting", None),
)


def _slug(value):
    return re.sub(r"[^a-z0-9_]+", "_", value.lower()).strip("_")


def _number(source_id):
    return source_id.rsplit(".", 1)[1]


def _room_rectangles(manifest):
    labels = {label: room_id for room_id, label in ROOMS.items()}
    rectangles = [(labels[label], x0, x1, z0, z1) for label, x0, x1, z0, z1 in manifest["runtime"]["rooms"]]
    # Fill the original unlabeled hall metadata gap; this never moves geometry.
    return [(room, x0, x1, 0.5 if room == "hall" else z0, z1) for room, x0, x1, z0, z1 in rectangles]


def _center(node):
    if node.get("bounds_world"):
        bounds = node["bounds_world"]
        return tuple((lo + hi) / 2 for lo, hi in zip(bounds["min"], bounds["max"]))
    matrix = node["matrix_world"]
    return matrix[12], matrix[13], matrix[14]


def _spatial_room(node, rectangles):
    x, _, z = _center(node)
    for room, x0, x1, z0, z1 in rectangles:
        if x0 <= x <= x1 and z0 <= z <= z1:
            return room
    def distance(rect):
        _, x0, x1, z0, z1 = rect
        return max(x0 - x, 0, x - x1) ** 2 + max(z0 - z, 0, z - z1) ** 2
    nearest = min(rectangles, key=distance)
    return nearest[0] if distance(nearest) <= 4 else None


def _affected_rooms(node, rectangles):
    bounds = node.get("bounds_world")
    if not bounds:
        return []
    x0, _, z0 = bounds["min"]
    x1, _, z1 = bounds["max"]
    return [room for room, a, b, c, d in rectangles if min(x1, b) > max(x0, a) and min(z1, d) > max(z0, c)]


def _construction(provenance_node):
    frames = provenance_node.get("frames", [])
    # First construction-section frame is the actual call; outer IIFE closing
    # lines (e.g. guest-bath line 340) must not override that call's provenance.
    for frame in frames:
        line = frame["line"]
        for start, end, section, room in _SECTIONS:
            if start <= line <= end:
                return line, section, room
    return None, "source_groups", None


def _mesh_label(node, trace, line, aliases):
    frames = trace.get("frames", [])
    functions = [frame.get("function", "") for frame in frames]
    lines = {frame["line"] for frame in frames}
    material = aliases.get(node["material_ids"][0], "") if node.get("material_ids") else ""
    if "wall" in functions:
        if 156 in lines:
            return "fix", "existing_door_leaf", "wall"
        if 153 in lines:
            return "window", "glazing", "wall"
        if lines.intersection({150, 151, 152, 154}):
            return "trim", "opening_frame", "wall"
        return "wall", "exterior_wall" if "ext" in functions else "interior_wall", "wall"
    for frame in frames:
        helper = frame.get("function", "")
        if helper in _HELPERS:
            category, item = _HELPERS[helper]
            if helper == "tvset" and 430 in lines:
                bounds = node.get("bounds_world")
                height = bounds["max"][1] - bounds["min"][1] if bounds else 0
                return "fix", "television" if height > 1 else "soundbar", helper
            return category, item, helper
    if line is None:
        raise ValueError(f"No construction provenance for physical mesh {node['source_id']}")
    if 166 <= line <= 178:
        item = {167: "lawn", 168: "main_slab", 169: "wing_slab", 170: "carport_slab",
                171: "porch_slab", 172: "porch_pavers", 173: "driveway", 174: "patio_deck",
                176: "oak_tree_trunk", 177: "oak_tree_canopy"}.get(line)
        if item:
            return "site", item, "site"
    if 180 <= line <= 185:
        return ("surface", "main_oak_floor", "floor") if line == 180 else ("floor", "floor_finish", "floor")
    if line == 192:
        return "fix", "french_entry_glass" if material == "glass" else "french_entry_leaf", "french_entry"
    if line in {205, 212, 213}:
        return "wall", "exterior_block_brick", "wall"
    if line in {206, 209, 211}:
        return "trim", "clerestory_frame", "clerestory"
    if line == 208:
        return "window", "clerestory_glass", "clerestory"
    if line == 214:
        return "site", "porch_fin_screen", "site"
    if line in {229, 231}:
        return "wall", "shower_chase" if line == 229 else "kitchen_closet_block", "wall"
    if line in {232, 235, 238}:
        return "fix", "closet_door_panel", "closet"
    if line == 233:
        return "fix", "closet_vent_grille", "closet"
    if line in {234, 236}:
        return "trim", "closet_casing", "closet"
    if line in {242, 243}:
        return "surface", "main_ceiling", "quad"
    if line in {245, 246, 251, 253}:
        return "roof", "roof_plane", "roof"
    if line in {247, 249}:
        return "surface", "ceiling_beam", "roof"
    if line in {248, 250}:
        return "ceiling", "room_ceiling", "roof"
    if line in {252, 254}:
        return "site", "porch_post" if line == 252 else "patio_post", "site"
    if line in _DIRECT:
        category, item = _DIRECT[line]
        if line in {276, 281, 286} and material == "counter":
            return "cab", "countertop", "direct"
        if line == 276 and material == "black":
            return "fix", "cooktop", "direct"
        if line == 282:
            item = {"porcelain": "sink", "chrome": "faucet", "white": "dishwasher"}.get(material, item)
        if line == 309 and material == "white":
            return "furn", "central_white_furnishing", "direct"
        if line == 319 and node.get("roof_member"):
            return "fix", "laundry_light", "direct"
        if line == 329 and material == "linen":
            return "deco", "shower_curtain_or_towel", "direct"
        if line in {336, 346} and material == "porcelain":
            return "fix", "vanity_basin", "direct"
        if line in {338, 272} and material == "shade":
            return "fix", "wall_light", "direct"
        if line == 346 and material == "mirror":
            return "fix", "vanity_mirror", "direct"
        if line == 344 and material == "chrome":
            return "fix", "shower_fixture", "direct"
        if line in {437, 457} and "RB" in functions:
            return "furn", "ottoman", "direct"
        return category, item, "direct"
    raise ValueError(f"Unclassified source mesh {node['source_id']} at source line {line}: {frames}")


def _collection(node, category, room):
    if node.get("style_id"):
        root = "style." + node["style_id"]
        return root + ("/" + root + "." + room if room else "")
    if node.get("wall_a_member"):
        return "structure/structure.kitchen_wall_a"
    if node.get("roof_member"):
        return "roof" + ("/roof." + room if room else "")
    if node.get("type") == "Sprite":
        return "rooms"
    if category == "site":
        return "site"
    if category in {"furn", "fix", "cab", "deco"}:
        return "fixtures" + ("/fixtures." + room if room else "")
    return "structure" + ("/structure." + room if room else "")


def build_organization(manifest: Mapping, provenance: Mapping, door_overrides: Mapping | None = None) -> dict:
    """Return complete object/material rename metadata; never mutate inputs.

    `door_overrides` is keyed by immutable source_id and supplied by the door
    inventory module. It may replace names/categories/rooms/collection paths.
    """
    if manifest.get("source_sha256") != provenance.get("source_sha256") or manifest.get("seed") != provenance.get("seed"):
        raise ValueError("Semantic provenance does not match the source extraction")
    if not provenance.get("replay_validation", {}).get("passed"):
        raise ValueError("Semantic provenance replay must pass before organization")
    traces = {node["source_id"]: node for node in provenance["nodes"]}
    ids = [node["source_id"] for node in manifest["nodes"]]
    if len(set(ids)) != len(ids) or set(ids) != set(traces) or len(traces) != len(provenance["nodes"]):
        raise ValueError("Semantic provenance source-node inventory differs")
    material_meta = {item["source_id"]: item for item in provenance.get("materials", [])}
    aliases = {key: value.get("source_material_key") for key, value in material_meta.items()}
    rectangles = _room_rectangles(manifest)
    roots = {style["root_id"]: style["id"] for style in manifest["styles"]}
    runtime = manifest["runtime"]
    overrides = dict(door_overrides or {})
    if set(overrides) - set(ids):
        raise ValueError("Door overrides reference unknown source IDs")
    records = []
    for node in manifest["nodes"]:
        source_id = node["source_id"]
        trace = traces[source_id]
        line, section, room_hint = _construction(trace)
        room = room_hint or _spatial_room(node, rectangles)
        if line in {453, 454}:
            room = "entry"
        if line in {181, 182, 183, 184, 185, 248, 250}:
            room = {181: "bedroom_3", 182: "kitchen", 183: "guest_bath", 184: "primary_bath",
                    185: "laundry_storage", 248: "bedroom_3", 250: "laundry_storage"}[line]
        number = _number(source_id)
        if node.get("geometry"):
            category, item, helper = _mesh_label(node, trace, line, aliases)
            if helper == "fan":
                room = _spatial_room(node, rectangles)
            if category in {"site", "surface", "roof"}:
                name = f"{category}.{item}.{number}" if category != "roof" else f"roof.{number}"
                if category in {"site", "surface", "roof"} and not room_hint:
                    room = None
            elif category == "wall":
                exterior = section == "exterior_walls" or item.startswith("exterior")
                name = f"wall.{'ext' if exterior else 'int'}.{number}"
            else:
                if room is None:
                    raise ValueError(f"Room could not be established for {source_id}: {item}")
                name = f"{category}.{room}.{number}" if category in {"floor", "ceiling", "window", "trim"} else f"{category}.{room}.{item}.{number}"
        elif node["type"] == "Sprite":
            if room is None:
                raise ValueError(f"Room label has no room: {source_id}")
            category, item, helper = "label", "room_label", "label"
            name = f"label.{room}"
        elif node["type"].endswith("Light"):
            category, item, helper = "fix", _slug(node["type"]), "light"
            if node["type"] in {"AmbientLight", "HemisphereLight", "DirectionalLight"}:
                room = None
                name = f"group.lighting.{item}.{number}"
            else:
                name = f"fix.{room}.point_light.{number}" if room else f"site.light.{number}"
        else:
            category, item, helper = "group", "source_group", "group"
            special = {runtime["roof_id"]: "roof", runtime["label_id"]: "room_labels",
                       runtime["wall_a_id"]: "kitchen_partition"}
            if source_id in roots:
                item, room = "style." + roots[source_id], None
            elif source_id in special:
                item, room = special[source_id], None
            elif node["type"] == "Scene":
                item, room = "house", None
            elif node["type"] == "Object3D":
                item, room = "sun_target", None
            else:
                helper = next((frame["function"] for frame in trace.get("frames", []) if frame.get("function") in _HELPERS), "group")
                item = _HELPERS.get(helper, ("group", "asset"))[1]
                if helper == "fan":
                    room = _spatial_room(node, rectangles)
            name = f"group.{room + '.' if room else ''}{item}.{number}"
        record = {"source_id": source_id, "name": name, "room_id": room, "category": category,
                  "item": item, "display_name": item.replace("_", " "),
                  "collection_path": _collection(node, category, room), "source_section": section,
                  "source_line": line, "source_lines": sorted({frame["line"] for frame in trace.get("frames", [])}),
                  "source_helper": helper, "source_parent_id": node.get("parent_id"),
                  "style_id": node.get("style_id"), "roof_member": node.get("roof_member", False),
                  "wall_a_member": node.get("wall_a_member", False),
                  "affected_room_ids": _affected_rooms(node, rectangles)}
        record.update(overrides.get(source_id, {}))
        if record["source_id"] != source_id:
            raise ValueError("Door overrides may not replace immutable source IDs")
        problems = validate_name(record["name"])
        if problems:
            raise ValueError("; ".join(problems))
        records.append(record)
    names = [record["name"] for record in records]
    if len(names) != len(set(names)):
        raise ValueError("Semantic names are not unique")
    usage = defaultdict(list)
    for node, record in zip(manifest["nodes"], records):
        for material_id in node.get("material_ids", []):
            usage[material_id].append(record)
    materials = []
    for material in manifest["materials"]:
        source_id = material["source_id"]
        meta = material_meta.get(source_id, {})
        texture_keys = meta.get("source_texture_keys", {})
        uses = usage[source_id]
        styles = {record["style_id"] for record in uses}
        style = next(iter(styles)) if len(styles) == 1 and None not in styles else "shared"
        family = (texture_keys.get("map") or [meta.get("source_material_key")])[0]
        if not family:
            family = "room_label" if material["type"] == "SpriteMaterial" else Counter(record["item"] for record in uses).most_common(1)[0][0]
        family = _slug(family)
        materials.append({"source_id": source_id, "name": f"mat.{family}.{style}.{_number(source_id)}",
                          "family": family, "style_id": style, "source_material_key": meta.get("source_material_key"),
                          "source_texture_keys": texture_keys})
    return {"schema_version": 1, "source_sha256": manifest["source_sha256"], "seed": manifest["seed"],
            "extraction_manifest_sha256": provenance.get("extraction_manifest_sha256"),
            "nodes": records, "materials": materials,
            "statistics": {"nodes": len(records), "meshes": sum(bool(node.get("geometry")) for node in manifest["nodes"]),
                           "materials": len(materials), "categories": dict(Counter(record["category"] for record in records)),
                           "source_ids_preserved": True, "geometry_modified": False}}
