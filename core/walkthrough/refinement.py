"""Plan restrained albedo detail without moving source patterns or changing UVs.

This is a separate, opt-in pass over the saved PBR source. It does not revise the
first material pass or reconstruct a scene. Image processing belongs in the
Blender/build layer; this module classifies every original material and records
the immutable source proof, registered pixel constraints, and delivery sizes.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
from copy import deepcopy
import hashlib

from .materials import classify_surface, rgba8_mip_bytes


SCHEMA_VERSION = 1
RECIPE_VERSION = 1

# Only finishes evidenced by an existing color texture are eligible. These
# patterns describe fine color variation, never new boards, veins, grout or art.
SURFACES = {
    "oak_floor": ("wood_horizontal", "wood_grain_horizontal", "u", "wood"),
    "deck_wood": ("wood_horizontal", "wood_grain_horizontal", "u", "wood"),
    "finished_wood": ("wood", "wood_grain", "v", "wood"),
    "woven_fabric": ("woven", "woven_fibers", None, "fabric"),
    "boucle_fabric": ("boucle", "boucle_loops", None, "fabric"),
    "jute_rug": ("woven", "woven_fibers", None, "fabric"),
    "rug": ("woven", "woven_fibers", None, "rug"),
    "concrete_or_masonry": ("mineral", "mineral", None, "mineral"),
    "brick": ("mineral", "mineral", None, "mineral"),
    "terrazzo": ("polished_stone", "polished_stone", None, "stone"),
    "marble": ("polished_stone", "polished_stone", None, "stone"),
    "decorative_stone": ("polished_stone", "polished_stone", None, "stone"),
}

ALGORITHM = {
    "id": "registered_monochromatic_microdetail",
    "recipe_version": RECIPE_VERSION,
    "working_color_space": "srgb_code_values_0_255",
    "reference_resampling": "bilinear",
    "bilinear_coordinates": "(destination_pixel_center / scale) - 0.5; clamp source borders",
    "alpha_resampling": "nearest",
    "mean_block_source_pixels": 8,
    "mean_constraint": "zero_mean_delta_in_registered_8x8_source_pixel_blocks",
    "max_delta_code_values": 5,
    "rgb_delta": "identical_signed_addition_to_all_three_channels",
    "eligible_rgb_range_code_values": [5, 250],
    "clip_policy": "zero_detail_unless_all_reference_rgb_channels_are_within_eligible_range",
    "block_normalization": "subtract_eligible_pixel_mean_then_scale_whole_block_to_maximum_absolute_delta_5",
    "protect_edges": True,
    "edge_reference": "original_bound_source_pixels",
    "edge_threshold_code_values": 16,
    "edge_detection": "maximum_absolute_rgb_difference_against_four_clamped_neighbors_greater_than_threshold",
    "edge_dilation_source_pixels": 1,
    "edge_mask_resampling": "nearest",
    "preserve_boundary_positions": True,
    "geometry_displacement": False,
    "new_macro_patterns": False,
    "new_wear_or_damage": False,
    "baked_lighting": False,
    "alignment_search": False,
    "delivery_derivation": "resample_master_without_reseeding_or_rephasing_detail",
}


def _index(records, label):
    result = {}
    for record in records:
        identity = record.get("source_id")
        if not isinstance(identity, str) or not identity or identity in result:
            raise ValueError(f"Missing or duplicate {label} source_id: {identity!r}")
        result[identity] = record
    return result


def _dimensions(width, height):
    if any(isinstance(value, bool) or not isinstance(value, int) or value <= 0
           for value in (width, height)):
        raise ValueError("Image dimensions must be positive integers")


def delivery_dimensions(width: int, height: int, surface_family: str) -> dict:
    """Preserve aspect and native phone resolution except selected small maps."""
    _dimensions(width, height)
    if surface_family not in SURFACES:
        raise ValueError(f"Ineligible albedo surface: {surface_family}")
    kind = SURFACES[surface_family][3]

    def at_size(long_edge):
        scale = long_edge / max(width, height)
        result = [round(width * scale), round(height * scale)]
        if min(result) <= 0 or result[0] * height != result[1] * width:
            raise ValueError("Target texture dimensions cannot preserve source aspect exactly")
        return result

    phone = [width, height]
    if kind == "wood" and max(width, height) == 256:
        phone = at_size(512)
    elif kind == "fabric" and max(width, height) == 128:
        phone = at_size(256)
    return {"master_size": at_size(2048), "mobile_size": phone,
            "desktop_size": at_size(1024 if kind in {"wood", "stone"} else 512)}


def _seed(seed, image_id):
    # The image identity, not iteration order, determines repeatable detail.
    text = f"albedo-refinement-v{RECIPE_VERSION}:{seed}:{image_id}"
    return int.from_bytes(hashlib.sha256(text.encode("ascii")).digest()[:4], "little")


def build_albedo_refinement_plan(manifest: Mapping, organization: Mapping) -> dict:
    """Audit all materials; emit one master per eligible captured color image.

    The source PNG is provenance, not a presumed replacement coordinate frame.
    The Blender applicator must identify and hash the actual bound input image
    and prove its relationship to that PNG before processing pixels. Only the
    existing Base Color image binding is replaced. Bump and other uses of the
    same original image, its vector branch, and all material factors stay intact.
    """
    if (not manifest.get("source_sha256") or not isinstance(manifest.get("seed"), int)
            or isinstance(manifest.get("seed"), bool)
            or manifest.get("source_sha256") != organization.get("source_sha256")
            or manifest.get("seed") != organization.get("seed")):
        raise ValueError("Albedo organization does not match the source extraction")
    source = _index(manifest["materials"], "material")
    semantics = _index(organization["materials"], "semantic material")
    textures = _index(manifest["textures"], "texture")
    images = _index(manifest["images"], "image")
    if set(source) != set(semantics):
        raise ValueError("Semantic material inventory differs from original inventory")
    for texture in textures.values():
        if texture.get("image_id") not in images:
            raise ValueError(f"Texture references unknown image: {texture['source_id']}")
    usage = defaultdict(list)
    for node in manifest["nodes"]:
        for material_id in node.get("material_ids", []):
            if material_id not in source:
                raise ValueError(f"Node references unknown material: {material_id}")
            usage[material_id].append(node["source_id"])

    records = []
    selected = defaultdict(list)
    for material_id in sorted(source):
        material, semantic = source[material_id], semantics[material_id]
        surface, _, evidence = classify_surface(material, semantic)
        for texture_id in material.get("maps", {}).values():
            if texture_id not in textures:
                raise ValueError(f"Material references unknown texture: {material_id}")
        texture_id = material.get("maps", {}).get("map")
        texture = textures[texture_id] if texture_id else None
        image_id = texture["image_id"] if texture else None
        eligible = surface in SURFACES and image_id is not None
        record = {
            "source_id": material_id, "semantic_name": semantic["name"],
            "surface_family": surface, "style_id": semantic.get("style_id"),
            "action": "refine_albedo" if eligible else "preserve",
            "classification_evidence": evidence,
            "reason": ("Existing natural-surface color image; registered fine detail only" if eligible
                       else "No existing color texture" if surface in SURFACES
                       else "Finish, artwork, organic content or non-color role excluded from this pass"),
            "refined_image_id": f"albedo.refined.{image_id}" if eligible else None,
            "source_image_id": image_id, "source_texture_id": texture_id,
            "source_texture_keys": deepcopy(semantic.get("source_texture_keys", {})),
            "source_state": deepcopy(material),
            "source_texture_state": deepcopy(texture),
            "source_node_ids": sorted(set(usage[material_id])),
            "preserve": {key: True for key in (
                "geometry", "uv0", "texture_transform", "material_assignment",
                "color_factor", "opacity", "emission", "roughness", "metallic",
                "existing_normal_and_orm", "other_texture_slots", "original_packed_images")},
        }
        records.append(record)
        if eligible:
            selected[image_id].append(record)

    outputs = []
    for image_id in sorted(selected):
        uses = selected[image_id]
        families = sorted({record["surface_family"] for record in uses})
        recipes = {SURFACES[family] for family in families}
        if len(recipes) != 1:
            raise ValueError(f"Shared image has incompatible refinement roles: {image_id}")
        profile, pattern, axis, kind = recipes.pop()
        image = images[image_id]
        width, height = image["width"], image["height"]
        _dimensions(width, height)
        # Source blocks and output pixels must have exact registered boundaries.
        if width % 8 or height % 8:
            raise ValueError(f"Image dimensions do not support registered 8-pixel blocks: {image_id}")
        outputs.append({
            "refined_image_id": f"albedo.refined.{image_id}",
            "refined_from_image_id": image_id,
            "source_image": deepcopy(image),
            "surface_family": families[0], "surface_families": families,
            "profile_id": profile, "pattern": pattern, "grain_axis": axis,
            "surface_kind": kind, "seed": _seed(manifest["seed"], image_id),
            "material_ids": sorted(record["source_id"] for record in uses),
            "texture_ids": sorted({record["source_texture_id"] for record in uses}),
            "source_texture_keys": sorted({key for record in uses
                                            for key in record["source_texture_keys"].get("map", [])}),
            **delivery_dimensions(width, height, families[0]),
            "max_delta_code_values": ALGORITHM["max_delta_code_values"],
            "mean_block_source_pixels": ALGORITHM["mean_block_source_pixels"],
            "protect_edges": True, "color_space": "sRGB", "alpha_resampling": "nearest",
            "replace_binding_role": "base_color_only",
        })

    # Estimates assume refined albedo replaces, rather than also uploads, the
    # original albedo. Originals remain packed in Blender for provenance.
    output_by_source = {item["refined_from_image_id"]: item for item in outputs}
    memory = {}
    for tier in ("master", "mobile", "desktop"):
        sizes = [output_by_source[key][f"{tier}_size"] if key in output_by_source
                 else [image["width"], image["height"]] for key, image in sorted(images.items())]
        total = sum(rgba8_mip_bytes(*size) for size in sizes)
        memory[tier] = {"unique_albedo_and_preserved_image_count": len(images),
                        "rgba8_mip_bytes": total, "rgba8_mip_mib": total / 1024**2,
                        "refined_image_count": len(outputs)}
    return {
        "schema_version": SCHEMA_VERSION, "recipe_version": RECIPE_VERSION,
        "source_sha256": manifest["source_sha256"], "seed": manifest["seed"],
        "scope": "Fine albedo detail on evidenced existing wood, textile, mineral and stone images; original large patterns and material factors remain.",
        "algorithm": deepcopy(ALGORITHM),
        "binding_contract": {
            "required_apply_evidence": ["bound_input_image_name", "bound_input_sha256", "bound_input_size",
                                        "source_to_bound_orientation", "source_to_bound_pixel_proof"],
            "processing_reference": "actual_bound_blender_image_in_its_existing_pixel_coordinates",
            "orientation": "prove_identity_or_explicit_flip_before_processing_no_alignment_search",
            "replacement_metadata_key": "refined_from_image_id",
            "duplicate_source_image_id_forbidden": True,
            "retain_all_original_images": True,
            "preserve_original_vector_graph": True,
            "preserve_non_color_uses_of_shared_images": True,
        },
        "validation": {
            "reference": "registered_bilinear_resample_of_actual_bound_input",
            "alpha_reference": "registered_nearest_resample_of_actual_bound_input",
            "source_block_size_pixels": 8,
            "max_float_rgb_delta_code_values": 5,
            "max_rgb_delta_code_values": 5.51,
            "quantization_tolerance_code_values": .51,
            "max_block_mean_delta_code_values": .51,
            "max_chroma_delta_code_values": 1.01,
            "max_protected_edge_or_ineligible_delta_code_values": .51,
            "alpha_8bit_exact": True,
            "registered_multiscale_comparison": True,
            "registered_edge_comparison": True,
            "alignment_search": False,
        },
        "materials": records, "images": outputs,
        "preserved_image_ids": sorted(set(images) - set(selected)),
        "texture_memory": {
            "assumption": "Unique RGBA8 images with full mips; originals replaced for delivery. Excludes normal/ORM, duplicate orientation bindings, texture-instance clones, geometry, render targets and driver overhead; not measured VRAM.",
            **memory,
        },
        "coverage": {
            "source_material_count": len(records),
            "refined_material_count": sum(record["action"] == "refine_albedo" for record in records),
            "preserved_material_count": sum(record["action"] == "preserve" for record in records),
            "source_image_count": len(images), "refined_image_count": len(outputs),
            "refined_mesh_count": len({node_id for uses in selected.values() for record in uses
                                       for node_id in record["source_node_ids"]}),
            "refined_materials_by_family": dict(sorted(Counter(record["surface_family"] for record in records
                                                               if record["action"] == "refine_albedo").items())),
            "refined_images_by_kind": dict(sorted(Counter(item["surface_kind"] for item in outputs).items())),
        },
    }
