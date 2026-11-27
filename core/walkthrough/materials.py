"""Source-faithful PBR microdetail plan; no Blender or image-library dependency.

The first upgrade preserves every original albedo pixel, tint, UV, texture
transform and material binding. Shared normal/roughness maps improve surface
response. Profile families describe microscopic detail, never replacement
finishes, grout layouts, wood planks, artwork, or decorative patterns.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from collections.abc import Mapping


SCHEMA_VERSION = 1
MIB = 1024 * 1024

# Eight surface families plus one baked wood-direction variant. Two RGBA8 mobile
# maps per profile consume about 24 MiB with full mip chains at 512 square.
PROFILES = {
    "wood": {"normal_pattern": "wood_grain", "roughness_variation": 0.12,
             "pattern_axis": "v"},
    "woven": {"normal_pattern": "woven_fibers", "roughness_variation": 0.07,
              "pattern_axis": None},
    "boucle": {"normal_pattern": "boucle_loops", "roughness_variation": 0.09,
               "pattern_axis": None},
    "plaster": {"normal_pattern": "plaster", "roughness_variation": 0.07,
                "pattern_axis": None},
    "mineral": {"normal_pattern": "mineral", "roughness_variation": 0.13,
                "pattern_axis": None},
    "tile": {"normal_pattern": "ceramic", "roughness_variation": 0.07,
             "pattern_axis": None},
    "polished_stone": {"normal_pattern": "polished_stone", "roughness_variation": 0.10,
                       "pattern_axis": None},
    "brushed_metal": {"normal_pattern": "brushed_metal", "roughness_variation": 0.10,
                      "pattern_axis": "v"},
    # Rotate the scalar height field before deriving tangent-space normals.
    # No UV rotation is needed, avoiding rotated-texture exporter discrepancies.
    "wood_horizontal": {"normal_pattern": "wood_grain_horizontal", "roughness_variation": 0.12,
                        "pattern_axis": "u", "orientation_variant_of": "wood"},
}


def rgba8_mip_bytes(width: int, height: int, *, mipmaps: bool = True) -> int:
    """Exact RGBA8 storage estimate for dimensions, including NPOT mip levels."""
    if isinstance(width, bool) or isinstance(height, bool) or not isinstance(width, int) or not isinstance(height, int) or min(width, height) <= 0:
        raise ValueError("Texture dimensions must be positive integers")
    total = 0
    while True:
        total += width * height * 4
        if not mipmaps or width == height == 1:
            return total
        width, height = max(1, width // 2), max(1, height // 2)


def _index(records, label):
    result = {}
    for record in records:
        identity = record.get("source_id")
        if not isinstance(identity, str) or not identity or identity in result:
            raise ValueError(f"Missing or duplicate {label} source_id: {identity!r}")
        result[identity] = record
    return result


def estimate_source_texture_memory(manifest: Mapping) -> dict:
    """Report image-deduplicated and per-texture-instance RGBA8 estimates.

    They are accounting scenarios, not measured VRAM. Drivers may allocate more;
    identical image references/transform clones may or may not share GPU storage.
    KTX2 delivery and lazy style loading are separate later optimizations.
    """
    images = _index(manifest["images"], "image")
    textures = _index(manifest["textures"], "texture")
    materials = _index(manifest["materials"], "material")
    mesh_material_ids = {material_id for node in manifest["nodes"] if node.get("geometry")
                         for material_id in node.get("material_ids", [])}
    mesh_texture_ids = {texture_id for material_id in mesh_material_ids
                        for texture_id in materials[material_id].get("maps", {}).values()}
    mesh_image_ids = {textures[texture_id]["image_id"] for texture_id in mesh_texture_ids}

    def memory(image):
        return rgba8_mip_bytes(image["width"], image["height"])

    cases = {
        "all_unique_images": list(images.values()),
        "mesh_unique_images": [images[key] for key in sorted(mesh_image_ids)],
        "all_texture_instances": [images[texture["image_id"]] for texture in textures.values()],
        "mesh_texture_instances": [images[textures[key]["image_id"]] for key in sorted(mesh_texture_ids)],
    }
    return {"format": "RGBA8", "includes_mipmaps": True,
            "assumption": "Full mip chains, all styles resident; excludes render targets, geometry, driver overhead and compression.",
            "cases": {name: {"count": len(items), "bytes": sum(memory(item) for item in items),
                             "mib": sum(memory(item) for item in items) / MIB}
                      for name, items in cases.items()}}


def classify_surface(material: Mapping, semantic: Mapping) -> tuple[str, str | None, str]:
    """Use captured M/TX identities first; semantic usage only when necessary."""
    family = semantic["family"].lower()
    key = (semantic.get("source_material_key") or "").lower()
    texture_keys = semantic.get("source_texture_keys", {})
    albedo_keys = {name.lower() for name in texture_keys.get("map", [])}
    bump_keys = {name.lower() for name in texture_keys.get("bumpMap", [])}
    known = albedo_keys or {family}
    if material["type"] == "SpriteMaterial":
        return "room_label", None, "Original non-PBR room-label material"
    if key == "glass" or material.get("transparent"):
        return "glass", None, "Preserve source glass tint, alpha and transmission approximation"
    if key == "mirror":
        return "mirror", None, "Mirror upgrade depends on a later reflection/lighting pass"
    if any(value > 0 for value in material.get("emissive", [0, 0, 0])):
        return "emissive_shade", None, "Preserve original lamp emission and shade surface"
    if family in {"television"}:
        return "display_screen", None, "Preserve the smooth source display surface"
    if key == "leaf" or family in {"vase_branches"}:
        return "foliage_or_blossom", None, "Source foliage/flower colors must not acquire unrelated surface detail"
    if key == "bark":
        return "bark", None, "One source bark material serves both tree trunk and tiny decorative stems"
    if "grass" in known:
        return "grass", None, "Preserve original lawn texture and layout"
    if family in {"wall_art", "red_wall_print", "cabinet_top_art", "door_wall_art", "books"}:
        return "printed_art_or_paper", None, "Preserve artwork/book colors and printed imagery"
    if family == "bowl_contents":
        return "fruit", None, "Preserve source fruit skins without invented damage or markings"
    if "oak" in known:
        return "oak_floor", "wood_horizontal", "Captured TX.oak plank texture, horizontal grain baked into the detail maps"
    if known.intersection({"honey", "walnut", "lightoak", "deck"}):
        return ("deck_wood", "wood_horizontal", "Captured TX.deck boards, horizontal grain baked into the detail maps") if "deck" in known else (
            "finished_wood", "wood", "Captured wood texture identity")
    if "boucle" in known:
        return "boucle_fabric", "boucle", "Captured TX.boucle fibers"
    if "weave" in known or "weave" in bump_keys or key in {"linen", "olive", "fabricg"}:
        return "woven_fabric", "woven", "Captured weave bump/albedo or explicit original fabric material"
    if known.intersection({"rug", "jute"}):
        return "jute_rug" if "jute" in known else "rug", "woven", "Original rug/jute pattern remains the albedo"
    if known.intersection({"subway", "sqtile", "mosaic"}):
        return "ceramic_tile", "tile", "Captured tile pattern; no new grout grid or tile size"
    if known.intersection({"terrazzo", "marble"}):
        return "terrazzo" if "terrazzo" in known else "marble", "polished_stone", "Captured aggregate/vein pattern"
    if material.get("maps", {}).get("map") and material.get("roughness") == .2 and material.get("metalness") == .05:
        return "decorative_stone", "polished_stone", "Original stone() helper's textured .2 roughness/.05 metalness material"
    if key in {"steel", "chrome"} or material.get("metalness", 0) >= .8:
        return "metal", "brushed_metal", "Original metalness and explicit steel/chrome/brass response"
    if key in {"porcelain", "pink"} or family in {"pink_bathtub", "table_setting", "potted_plant"}:
        return "glazed_ceramic", "tile", "Original porcelain/tub/ceramic vessel identity"
    if known.intersection({"concrete", "pavers", "block", "brick"}):
        return "brick" if "brick" in known else "concrete_or_masonry", "mineral", "Captured mineral surface texture"
    if "vinyl" in known:
        return "vinyl", "mineral", "Fine neutral microtexture only; retain vinyl speckle and color"
    if known.intersection({"panel", "batten", "kpanel", "wallpaper"}):
        return "painted_panel" if "wallpaper" not in known else "wallpaper", "plaster", "Original panel/paper pattern retained, no added seams"
    if key == "wall" or family in {"guest_bath_pink_wall", "living_accent_paint", "entry_wall_paint", "primary_bedroom_accent_paint"}:
        return "wall_paint", "plaster", "Original painted wall material"
    if key in {"white", "beam", "roof", "black", "dark", "teal", "navy", "blush"} or family == "roof_plane":
        return "painted_solid", "plaster", "Shared solid-color source material; preserve mixed-use identity without inventing wood grain"
    if key == "counter" or family == "vanity":
        return "solid_counter", "polished_stone", "Original solid countertop; no new stone veins or aggregate"
    raise ValueError(f"Unclassified original material {material['source_id']} ({family}, {key})")


def _response(surface, source):
    """Conservative response targets; albedo/metalness remain unchanged."""
    roughness = source.get("roughness")
    normal = 0.0
    target = roughness
    if surface == "oak_floor": target, normal = .42, .30
    elif surface == "finished_wood": target, normal = min(roughness, .38), .24
    elif surface == "deck_wood": target, normal = .76, .30
    elif surface == "boucle_fabric": target, normal = .98, .50
    elif surface == "woven_fabric": target, normal = .96, .36
    elif surface in {"rug", "jute_rug"}: target, normal = .98, .40
    elif surface == "ceramic_tile": target, normal = .28 if roughness >= .4 else roughness, .12
    elif surface == "glazed_ceramic": target, normal = min(roughness, .26), .08
    elif surface in {"terrazzo", "marble"}: target, normal = .28, .08
    elif surface == "decorative_stone": target, normal = .22, .065
    elif surface == "metal": target, normal = min(roughness, .28), .06
    elif surface in {"concrete_or_masonry", "brick"}: target, normal = min(roughness, .88), .26
    elif surface == "vinyl": target, normal = .55, .045
    elif surface == "painted_panel": target, normal = min(roughness, .78), .08
    elif surface == "wallpaper": target, normal = .84, .05
    elif surface == "wall_paint": target, normal = .82, .16
    elif surface == "painted_solid": target, normal = min(roughness, .62), .035
    elif surface == "solid_counter": target, normal = min(roughness, .42), .025
    return {"roughness_factor": target, "metallic_factor": source.get("metalness"), "normal_strength": normal}


def _mapping(material, textures, surface):
    maps = material.get("maps", {})
    slot = "bumpMap" if maps.get("bumpMap") else "map" if maps.get("map") else None
    texture_id = maps.get(slot) if slot else None
    texture = textures[texture_id] if texture_id else None
    # Existing source mapping is preserved separately. Additional repeat affects
    # only new microdetail; it does not alter base-color UVs or pattern size.
    repeat = deepcopy(texture.get("repeat", [1, 1])) if texture else [1, 1]
    detail_repeat = [4, 4] if texture else [8, 8]
    if surface in {"boucle_fabric", "woven_fabric", "rug", "jute_rug"}:
        detail_repeat = [2, 2] if texture else [4, 4]
    return {"coordinate_set": "existing_uv0", "reference_slot": slot, "source_texture_id": texture_id,
            "repeat": repeat, "offset": deepcopy(texture.get("offset", [0, 0])) if texture else [0, 0],
            "rotation": texture.get("rotation", 0) if texture else 0,
            "center": deepcopy(texture.get("center", [0, 0])) if texture else [0, 0],
            "flip_y": texture.get("flip_y", True) if texture else True,
            "detail_repeat": detail_repeat, "effective_repeat": [a * b for a, b in zip(repeat, detail_repeat)],
            "detail_rotation": 0,
            "micro_rotation": 0,
            "grain_axis": "u" if surface in {"oak_floor", "deck_wood"} else "v" if surface in {"finished_wood", "metal"} else None}


def build_material_upgrade_plan(manifest: Mapping, organization: Mapping) -> dict:
    """Audit every original material and emit deterministic shared-map instructions."""
    if manifest.get("source_sha256") != organization.get("source_sha256") or manifest.get("seed") != organization.get("seed"):
        raise ValueError("Material organization does not match the source extraction")
    source = _index(manifest["materials"], "material")
    semantic = _index(organization["materials"], "semantic material")
    textures = _index(manifest["textures"], "texture")
    if set(source) != set(semantic):
        raise ValueError("Semantic material inventory differs from original inventory")
    usage = defaultdict(list)
    for node in manifest["nodes"]:
        for material_id in node.get("material_ids", []):
            if material_id not in source:
                raise ValueError(f"Node references unknown material {material_id}")
            usage[material_id].append(node["source_id"])
    records = []
    for source_id, material in source.items():
        info = semantic[source_id]
        surface, profile, evidence = classify_surface(material, info)
        state = deepcopy(material)
        response = _response(surface, material)
        record = {"source_id": source_id, "semantic_name": info["name"], "surface_family": surface,
                  "profile_id": profile, "action": "microdetail" if profile else "preserve",
                  "classification_evidence": evidence, "source_material_key": info.get("source_material_key"),
                  "source_texture_keys": deepcopy(info.get("source_texture_keys", {})),
                  "style_id": info.get("style_id"), "source_state": state, "parameters": response,
                  "source_roughness_factor": material.get("roughness"),
                  "detail_mapping": _mapping(material, textures, surface) if profile else None,
                  "preserve": {"albedo_pixels": True, "color_factor": True, "uvs": True,
                               "texture_transforms": True, "assignments": True, "opacity": True,
                               "emission": True, "metallic_factor": True, "geometry": True},
                  "source_node_ids": list(usage[source_id])}
        records.append(record)
    used = {record["profile_id"] for record in records if record["profile_id"]}
    profiles = []
    for index, (profile_id, spec) in enumerate(PROFILES.items()):
        if profile_id not in used:
            continue
        # The orientation variant uses the same seed as vertical wood; the
        # technical generator rotates its scalar field before differentiating.
        seed_index = 0 if profile_id == "wood_horizontal" else index
        profiles.append({"id": profile_id, **deepcopy(spec), "seed": manifest["seed"] + 101 * (seed_index + 1),
                         "master_size": 2048, "desktop_size": 1024, "mobile_size": 512,
                         "master_maps": ["normal", "orm"], "delivery_maps": ["normal", "orm"],
                         "normal_convention": "opengl_positive_y", "color_space": "non_color",
                         "roughness_multiplier_range": [1 - spec["roughness_variation"], 1.0],
                         "orm_channels": {"r": "constant_1_no_baked_ao", "g": "roughness_multiplier", "b": "constant_1_times_original_metallic_factor"},
                         "periodic": True, "geometry_displacement": False,
                         "macro_pattern_generation": False, "wear_or_damage": False})
    memory = estimate_source_texture_memory(manifest)
    upgraded_count = sum(record["profile_id"] is not None for record in records)
    for tier, size in (("master", 2048), ("desktop", 1024), ("mobile", 512)):
        added = len(profiles) * 2 * rgba8_mip_bytes(size, size)
        memory[tier] = {"profile_map_count": len(profiles) * 2, "additional_shared_bytes": added,
                        "additional_shared_mib": added / MIB,
                        "all_source_instances_plus_shared_bytes": memory["cases"]["all_texture_instances"]["bytes"] + added,
                        "all_source_instances_plus_shared_mib": (memory["cases"]["all_texture_instances"]["bytes"] + added) / MIB}
        cloned = upgraded_count * 2 * rgba8_mip_bytes(size, size)
        memory[tier]["per_material_clone_scenario"] = {
            "texture_instances": upgraded_count * 2, "additional_bytes": cloned,
            "all_source_instances_plus_detail_bytes": memory["cases"]["all_texture_instances"]["bytes"] + cloned,
            "all_source_instances_plus_detail_mib": (memory["cases"]["all_texture_instances"]["bytes"] + cloned) / MIB,
            "note": "KHR_texture_transform loaders may clone shared normal/ORM textures per material. Measure actual renderer residency before choosing delivery sizes."}
    memory["mobile_fallback_clone_scenarios"] = {
        str(size): {"all_source_instances_plus_detail_mib": (memory["cases"]["all_texture_instances"]["bytes"] + upgraded_count * 2 * rgba8_mip_bytes(size, size)) / MIB}
        for size in (256, 128)}
    return {"schema_version": SCHEMA_VERSION, "source_sha256": manifest["source_sha256"], "seed": manifest["seed"],
            "scope": "Shared PBR microdetail and conservative roughness changes; original albedo and geometry remain unchanged.",
            "materials": records, "profiles": profiles, "texture_memory": memory,
            "coverage": {"total_materials": len(records), "upgraded_materials": sum(record["profile_id"] is not None for record in records),
                         "preserved_materials": sum(record["profile_id"] is None for record in records),
                         "profile_count": len(profiles), "surface_families": dict(Counter(record["surface_family"] for record in records)),
                         "source_nodes_with_materials": len({identity for record in records for identity in record["source_node_ids"]})}}
