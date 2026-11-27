"""Albedo eligibility, source registration, budgets and immutable provenance."""
from copy import deepcopy

import pytest

from walkthrough.refinement import (
    ALGORITHM, SURFACES, build_albedo_refinement_plan, delivery_dimensions,
)


def fixture(family="oak", *, width=512, height=512, key=None, mapped=True,
            bump=False, roughness=.6, metalness=0, **updates):
    material = {
        "source_id": "mat.source.000031", "type": "MeshStandardMaterial",
        "color": [.8, .7, .6], "roughness": roughness, "metalness": metalness,
        "opacity": 1, "transparent": False, "emissive": [0, 0, 0],
        "maps": {"map": "texture.000001"} if mapped else {},
    }
    if bump:
        material["maps"]["bumpMap"] = "texture.000001"
    material.update(updates)
    semantic = {
        "source_id": material["source_id"], "name": "mat.oak.shared.000031",
        "family": family, "source_material_key": key, "style_id": "shared",
        "source_texture_keys": {"map": [family]} if mapped else {},
    }
    if bump:
        semantic["source_texture_keys"]["bumpMap"] = ["weave"]
    texture = {"source_id": "texture.000001", "image_id": "image.000020",
               "repeat": [.5, .25], "offset": [.1, .2], "rotation": .15,
               "center": [.5, .5], "flip_y": True, "encoding": 3001}
    manifest = {
        "source_sha256": "a" * 64, "seed": 20261124, "materials": [material],
        "textures": [texture] if mapped or bump else [],
        "images": [{"source_id": "image.000020", "width": width, "height": height,
                    "path": "textures/image.000020.png", "sha256": "b" * 64,
                    "mime_type": "image/png"}] if mapped or bump else [],
        "nodes": [{"source_id": "source.mesh.000001", "geometry": {"positions": [0, 0, 0]},
                   "material_ids": [material["source_id"]]}],
    }
    organization = {"source_sha256": manifest["source_sha256"], "seed": manifest["seed"],
                    "materials": [semantic]}
    return manifest, organization


def add_material(manifest, organization, *, family=None, material_id="mat.source.000032"):
    material, semantic = deepcopy(manifest["materials"][0]), deepcopy(organization["materials"][0])
    material["source_id"] = semantic["source_id"] = material_id
    if family:
        semantic["family"] = family
        semantic["source_texture_keys"] = {"map": [family]}
    manifest["materials"].append(material)
    organization["materials"].append(semantic)
    manifest["nodes"].append({"source_id": "source.mesh.000002", "geometry": {},
                              "material_ids": [material_id]})
    return material, semantic


def test_wood_plan_preserves_original_proof_and_existing_uv_graph():
    manifest, organization = fixture()
    before = deepcopy((manifest, organization))
    plan = build_albedo_refinement_plan(manifest, organization)
    record, image = plan["materials"][0], plan["images"][0]
    assert record["action"] == "refine_albedo"
    assert record["source_state"] == manifest["materials"][0]
    assert record["source_texture_state"] == manifest["textures"][0]
    assert image["source_image"] == manifest["images"][0]
    assert image["grain_axis"] == "u"
    assert image["pattern"] == "wood_grain_horizontal"
    assert image["replace_binding_role"] == "base_color_only"
    assert all(record["preserve"].values())
    assert (manifest, organization) == before
    manifest["materials"][0]["color"][0] = 0
    assert record["source_state"]["color"][0] == .8


def test_bound_image_orientation_and_provenance_must_be_proven_before_processing():
    plan = build_albedo_refinement_plan(*fixture())
    binding = plan["binding_contract"]
    assert set(binding["required_apply_evidence"]) == {
        "bound_input_image_name", "bound_input_sha256", "bound_input_size",
        "source_to_bound_orientation", "source_to_bound_pixel_proof",
    }
    assert binding["duplicate_source_image_id_forbidden"]
    assert binding["retain_all_original_images"]
    image = plan["images"][0]
    assert image["refined_from_image_id"] == "image.000020"
    assert image["refined_image_id"] != image["refined_from_image_id"]
    assert "source_image_id" not in image
    assert "source_id" not in image


@pytest.mark.parametrize("family,key,updates", [
    ("wall_art", None, {}), ("books", None, {}), ("television", None, {}),
    ("leaf", "leaf", {}), ("bark", "bark", {}), ("grass", None, {}),
    ("vase_branches", None, {}), ("bowl_contents", None, {}),
    ("wallpaper", None, {}), ("panel", None, {}), ("subway", None, {}),
    ("vinyl", None, {}), ("room_label", None, {"type": "SpriteMaterial"}),
    ("glass", "glass", {"transparent": True}),
    ("shade", "shade", {"emissive": [1, .8, .6]}),
])
def test_artwork_organic_objects_prints_and_other_finishes_are_excluded(family, key, updates):
    plan = build_albedo_refinement_plan(*fixture(family, key=key, **updates))
    assert plan["materials"][0]["action"] == "preserve"
    assert plan["images"] == []
    assert plan["preserved_image_ids"] == ["image.000020"]


def test_mapless_fabric_does_not_gain_a_new_color_map():
    plan = build_albedo_refinement_plan(*fixture("linen", key="linen", mapped=False))
    assert plan["materials"][0]["surface_family"] == "woven_fabric"
    assert plan["materials"][0]["action"] == "preserve"
    assert plan["images"] == []


def test_striped_fabric_albedo_uses_its_own_pattern_and_keeps_other_texture_slots():
    manifest, organization = fixture("dining_chair", width=128, height=128, bump=True)
    plan = build_albedo_refinement_plan(manifest, organization)
    record = plan["materials"][0]
    assert record["surface_family"] == "woven_fabric"
    assert record["source_state"]["maps"]["bumpMap"] == "texture.000001"
    assert plan["binding_contract"]["preserve_non_color_uses_of_shared_images"]
    assert plan["images"][0]["mobile_size"] == [256, 256]


@pytest.mark.parametrize("surface,native,phone,desktop", [
    ("oak_floor", 512, 512, 1024), ("deck_wood", 256, 512, 1024),
    ("finished_wood", 256, 512, 1024), ("woven_fabric", 128, 256, 512),
    ("boucle_fabric", 128, 256, 512), ("jute_rug", 128, 256, 512),
    ("rug", 512, 512, 512), ("rug", 256, 256, 512),
    ("concrete_or_masonry", 256, 256, 512), ("brick", 512, 512, 512),
    ("marble", 256, 256, 1024), ("decorative_stone", 512, 512, 1024),
])
def test_delivery_tiers_limit_phone_memory_and_keep_2k_masters(surface, native, phone, desktop):
    sizes = delivery_dimensions(native, native, surface)
    assert sizes == {"master_size": [2048, 2048], "mobile_size": [phone, phone],
                     "desktop_size": [desktop, desktop]}


def test_non_square_texture_aspect_is_not_stretched():
    sizes = delivery_dimensions(256, 128, "finished_wood")
    assert sizes["master_size"] == [2048, 1024]
    assert sizes["mobile_size"] == [512, 256]
    with pytest.raises(ValueError, match="aspect exactly"):
        delivery_dimensions(255, 128, "finished_wood")


@pytest.mark.parametrize("dimensions", [(0, 4), (-1, 4), (True, 4), (1.5, 4)])
def test_invalid_dimensions_are_rejected(dimensions):
    with pytest.raises(ValueError, match="positive integers"):
        delivery_dimensions(*dimensions, "finished_wood")


def test_image_recipes_are_deduplicated_without_rebinding_protected_materials():
    manifest, organization = fixture()
    add_material(manifest, organization)
    add_material(manifest, organization, family="wall_art", material_id="mat.source.000033")
    plan = build_albedo_refinement_plan(manifest, organization)
    assert len(plan["images"]) == 1
    assert plan["images"][0]["material_ids"] == ["mat.source.000031", "mat.source.000032"]
    assert plan["materials"][-1]["action"] == "preserve"
    assert plan["coverage"]["refined_material_count"] == 2
    assert plan["coverage"]["preserved_material_count"] == 1


def test_same_image_cannot_silently_gain_conflicting_grain_directions():
    manifest, organization = fixture()
    add_material(manifest, organization, family="walnut")
    with pytest.raises(ValueError, match="incompatible refinement roles"):
        build_albedo_refinement_plan(manifest, organization)


def test_inventory_order_does_not_change_image_seed_or_output_plan():
    manifest, organization = fixture()
    add_material(manifest, organization)
    expected = build_albedo_refinement_plan(manifest, organization)
    manifest["materials"].reverse()
    manifest["nodes"].reverse()
    organization["materials"].reverse()
    assert build_albedo_refinement_plan(manifest, organization) == expected


def test_stale_and_missing_provenance_and_unknown_references_fail_closed():
    manifest, organization = fixture()
    stale = deepcopy(organization)
    stale["source_sha256"] = "different"
    with pytest.raises(ValueError, match="does not match"):
        build_albedo_refinement_plan(manifest, stale)
    stale = deepcopy(organization)
    stale["materials"] = []
    with pytest.raises(ValueError, match="inventory differs"):
        build_albedo_refinement_plan(manifest, stale)
    stale_manifest = deepcopy(manifest)
    stale_manifest["images"] = []
    with pytest.raises(ValueError, match="unknown image"):
        build_albedo_refinement_plan(stale_manifest, organization)
    stale_manifest = deepcopy(manifest)
    stale_manifest["materials"][0]["maps"]["map"] = "missing"
    with pytest.raises(ValueError, match="unknown texture"):
        build_albedo_refinement_plan(stale_manifest, organization)


def test_registered_detail_bounds_do_not_allow_color_drift_or_shifted_seams():
    plan = build_albedo_refinement_plan(*fixture())
    algorithm, validation = plan["algorithm"], plan["validation"]
    assert algorithm["mean_block_source_pixels"] == 8
    assert algorithm["max_delta_code_values"] == 5
    assert algorithm["eligible_rgb_range_code_values"] == [5, 250]
    assert algorithm["edge_threshold_code_values"] == 16
    assert algorithm["edge_dilation_source_pixels"] == 1
    assert algorithm["edge_mask_resampling"] == algorithm["alpha_resampling"] == "nearest"
    assert validation["max_rgb_delta_code_values"] == 5.51
    assert validation["max_block_mean_delta_code_values"] == .51
    assert validation["max_chroma_delta_code_values"] == 1.01
    assert not algorithm["alignment_search"] and not validation["alignment_search"]
    assert not algorithm["new_macro_patterns"] and not algorithm["geometry_displacement"]
    assert validation["registered_multiscale_comparison"] and validation["registered_edge_comparison"]
    algorithm["max_delta_code_values"] = 99
    assert ALGORITHM["max_delta_code_values"] == 5


def test_registered_blocks_require_compatible_native_dimensions():
    with pytest.raises(ValueError, match="8-pixel blocks"):
        build_albedo_refinement_plan(*fixture(width=510, height=510))


def test_memory_is_image_deduplicated_and_explicitly_excludes_other_gpu_costs():
    manifest, organization = fixture("walnut", width=256, height=256)
    one = build_albedo_refinement_plan(manifest, organization)
    add_material(manifest, organization)
    two = build_albedo_refinement_plan(manifest, organization)
    assert one["texture_memory"] == two["texture_memory"]
    assert "not measured VRAM" in one["texture_memory"]["assumption"]
    assert one["texture_memory"]["mobile"]["rgba8_mip_bytes"] < one["texture_memory"]["master"]["rgba8_mip_bytes"]


def test_surface_allowlist_has_no_art_paint_foliage_or_synthetic_finish():
    assert set(SURFACES) == {"oak_floor", "deck_wood", "finished_wood", "woven_fabric", "boucle_fabric",
                             "jute_rug", "rug", "concrete_or_masonry", "brick", "terrazzo", "marble",
                             "decorative_stone"}
