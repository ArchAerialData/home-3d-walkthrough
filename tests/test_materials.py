"""Source-preserving PBR classification and honest texture-memory accounting."""
from copy import deepcopy
import pytest

from walkthrough.materials import (
    PROFILES, build_material_upgrade_plan, classify_surface,
    estimate_source_texture_memory, rgba8_mip_bytes,
)


def fixture(family="oak", *, key=None, maps=True, bump=False, roughness=.6, metalness=0,
            material_type="MeshStandardMaterial", **material_updates):
    material = {"source_id": "mat.source.000031", "type": material_type, "color": [.8, .7, .6],
                "roughness": roughness, "metalness": metalness, "opacity": 1, "transparent": False,
                "emissive": [0, 0, 0], "maps": {"map": "texture.000001"} if maps else {}}
    if bump:
        material["maps"]["bumpMap"] = "texture.000002"
    material.update(material_updates)
    semantic = {"source_id": material["source_id"], "name": "mat.oak.shared.000031", "family": family,
                "source_material_key": key, "source_texture_keys": {"map": [family]} if maps else {},
                "style_id": "shared"}
    if bump:
        semantic["source_texture_keys"]["bumpMap"] = ["weave"]
    textures = [{"source_id": "texture.000001", "image_id": "image.000001", "repeat": [.5, .25],
                 "offset": [.1, .2], "rotation": .15, "center": [0, 0], "flip_y": True}]
    if bump:
        textures.append({**textures[0], "source_id": "texture.000002", "repeat": [3, 2]})
    if not maps and not bump:
        textures = []
    manifest = {"source_sha256": "a" * 64, "seed": 20261124, "materials": [material], "textures": textures,
                "images": [{"source_id": "image.000001", "width": 512, "height": 512}] if textures else [],
                "nodes": [{"source_id": "source.mesh.000001", "geometry": {"positions": [0, 0, 0]},
                           "material_ids": [material["source_id"]]}]}
    organization = {"source_sha256": manifest["source_sha256"], "seed": manifest["seed"], "materials": [semantic]}
    return manifest, organization


def test_wood_upgrade_preserves_original_albedo_uvs_and_material_assignment_contract():
    manifest, organization = fixture()
    original = deepcopy((manifest, organization))
    plan = build_material_upgrade_plan(manifest, organization)
    item = plan["materials"][0]
    assert item["surface_family"] == "oak_floor"
    assert item["profile_id"] == "wood_horizontal"
    assert item["source_state"] == manifest["materials"][0]
    assert item["source_roughness_factor"] == .6
    assert item["parameters"]["roughness_factor"] == .42
    assert item["parameters"]["metallic_factor"] == 0
    assert all(item["preserve"].values())
    assert item["source_node_ids"] == ["source.mesh.000001"]
    assert (manifest, organization) == original


@pytest.mark.parametrize("family,axis,rotation", [("oak", "u", 0), ("deck", "u", 0),
                                                  ("honey", "v", 0), ("walnut", "v", 0), ("lightoak", "v", 0)])
def test_wood_grain_alignment_changes_only_the_new_detail_mapping(family, axis, rotation):
    manifest, organization = fixture(family)
    item = build_material_upgrade_plan(manifest, organization)["materials"][0]
    mapping = item["detail_mapping"]
    assert mapping["grain_axis"] == axis
    assert mapping["micro_rotation"] == rotation
    assert mapping["rotation"] == .15
    assert mapping["repeat"] == [.5, .25]
    assert mapping["offset"] == [.1, .2]
    assert mapping["effective_repeat"] == [2, 1]


def test_striped_fabric_uses_original_bump_mapping_not_stripe_color_as_surface_height():
    manifest, organization = fixture("dining_chair", bump=True, roughness=1)
    item = build_material_upgrade_plan(manifest, organization)["materials"][0]
    assert item["surface_family"] == "woven_fabric"
    assert item["detail_mapping"]["reference_slot"] == "bumpMap"
    assert item["detail_mapping"]["repeat"] == [3, 2]
    assert item["source_state"]["maps"]["map"] == "texture.000001"


@pytest.mark.parametrize("family,key,updates", [
    ("room_label", None, {"type": "SpriteMaterial"}),
    ("glass", "glass", {"transparent": True, "opacity": .2}),
    ("mirror", "mirror", {}), ("television", None, {}), ("wall_art", None, {}),
    ("books", None, {}), ("bark", "bark", {}), ("leaf", "leaf", {}),
    ("vase_branches", None, {}), ("bowl_contents", None, {}),
    ("shade", "shade", {"emissive": [1, .8, .6]}),
])
def test_special_surfaces_are_preserved_without_invented_surface_detail(family, key, updates):
    manifest, organization = fixture(family, key=key, maps=False)
    manifest["materials"][0].update(updates)
    item = build_material_upgrade_plan(manifest, organization)["materials"][0]
    assert item["action"] == "preserve"
    assert item["profile_id"] is None
    assert item["detail_mapping"] is None
    assert item["parameters"]["roughness_factor"] == manifest["materials"][0]["roughness"]
    assert item["parameters"]["normal_strength"] == 0


def test_semantically_named_dining_chair_brass_is_metal_not_fabric():
    manifest, organization = fixture("dining_chair", maps=False, roughness=.3, metalness=.85)
    item = build_material_upgrade_plan(manifest, organization)["materials"][0]
    assert item["surface_family"] == "metal"
    assert item["parameters"]["metallic_factor"] == .85


def test_original_procedural_stone_is_recognized_despite_object_usage_name():
    manifest, organization = fixture("entry_console", roughness=.2, metalness=.05)
    item = build_material_upgrade_plan(manifest, organization)["materials"][0]
    assert item["surface_family"] == "decorative_stone"
    assert item["profile_id"] == "polished_stone"


def test_shared_colored_solid_does_not_become_invented_visible_wood_grain():
    manifest, organization = fixture("dark", key="dark", maps=False, roughness=.4)
    item = build_material_upgrade_plan(manifest, organization)["materials"][0]
    assert item["surface_family"] == "painted_solid"
    assert item["profile_id"] == "plaster"
    assert item["detail_mapping"]["detail_repeat"] == [8, 8]


def test_rgba_memory_accounts_for_full_npot_mips_and_clone_scenario():
    assert rgba8_mip_bytes(3, 2) == 28  # 3x2 plus 1x1, at four bytes per pixel.
    assert rgba8_mip_bytes(512, 512, mipmaps=False) == 1048576
    manifest, organization = fixture()
    extra = deepcopy(manifest["materials"][0])
    extra["source_id"] = "mat.source.000032"
    manifest["materials"].append(extra)
    manifest["nodes"].append({"source_id": "source.mesh.000002", "geometry": {}, "material_ids": [extra["source_id"]]})
    semantic = deepcopy(organization["materials"][0])
    semantic["source_id"] = extra["source_id"]
    organization["materials"].append(semantic)
    plan = build_material_upgrade_plan(manifest, organization)
    assert plan["coverage"]["profile_count"] == 1
    mobile = plan["texture_memory"]["mobile"]
    assert mobile["per_material_clone_scenario"]["additional_bytes"] == 2 * mobile["additional_shared_bytes"]


def test_image_deduplication_is_not_mislabeled_as_texture_instance_memory():
    manifest, _ = fixture(bump=True)
    memory = estimate_source_texture_memory(manifest)
    assert memory["cases"]["all_texture_instances"]["bytes"] == 2 * memory["cases"]["all_unique_images"]["bytes"]


@pytest.mark.parametrize("dimensions", [(0, 1), (-1, 4), (1.5, 2), (True, 2)])
def test_memory_rejects_invalid_dimensions(dimensions):
    with pytest.raises(ValueError):
        rgba8_mip_bytes(*dimensions)


def test_profiles_use_supported_patterns_and_mobile_master_tiers():
    assert len(PROFILES) <= 10
    supported = {"wood_grain", "wood_grain_horizontal", "woven_fibers", "boucle_loops", "plaster", "mineral", "ceramic", "polished_stone", "brushed_metal"}
    assert {p["normal_pattern"] for p in PROFILES.values()} <= supported
    manifest, organization = fixture()
    profile = build_material_upgrade_plan(manifest, organization)["profiles"][0]
    assert (profile["master_size"], profile["desktop_size"], profile["mobile_size"]) == (2048, 1024, 512)
    assert profile["normal_convention"] == "opengl_positive_y"
    assert profile["master_maps"] == ["normal", "orm"]
    assert profile["delivery_maps"] == profile["master_maps"]
    assert "normal_amplitude" not in profile
    assert "pattern_cycles" not in profile
    assert profile["geometry_displacement"] is False
    assert profile["macro_pattern_generation"] is False


def test_plan_is_deterministic_and_refuses_stale_or_incomplete_material_inventory():
    manifest, organization = fixture()
    assert build_material_upgrade_plan(manifest, organization) == build_material_upgrade_plan(manifest, organization)
    stale = deepcopy(organization)
    stale["source_sha256"] = "different"
    with pytest.raises(ValueError, match="does not match"):
        build_material_upgrade_plan(manifest, stale)
    stale = deepcopy(organization)
    stale["materials"] = []
    with pytest.raises(ValueError, match="inventory differs"):
        build_material_upgrade_plan(manifest, stale)


def test_unknown_material_requires_explicit_classification_not_generic_noise():
    manifest, organization = fixture("unknown_finish", maps=False)
    with pytest.raises(ValueError, match="Unclassified original material"):
        classify_surface(manifest["materials"][0], organization["materials"][0])


def test_source_proof_keeps_all_metadata_including_nonstandard_render_fields():
    manifest, organization = fixture()
    source = manifest["materials"][0]
    source.update({"polygonOffset": True, "polygonOffsetFactor": 1, "polygonOffsetUnits": 4,
                   "depthWrite": False, "side": 2, "bumpScale": .008,
                   "future_source_metadata": {"retain": [1, 2, 3]}})
    item = build_material_upgrade_plan(manifest, organization)["materials"][0]
    assert item["source_state"] == source
    assert item["source_state"] is not source
    source["future_source_metadata"]["retain"].append(4)
    assert item["source_state"]["future_source_metadata"]["retain"] == [1, 2, 3]


def test_horizontal_wood_is_baked_direction_variant_with_no_new_uv_rotation():
    horizontal = build_material_upgrade_plan(*fixture("oak"))
    vertical = build_material_upgrade_plan(*fixture("honey"))
    hp, vp = horizontal["profiles"][0], vertical["profiles"][0]
    assert hp["id"] == "wood_horizontal"
    assert hp["normal_pattern"] == "wood_grain_horizontal"
    assert hp["orientation_variant_of"] == "wood"
    assert hp["seed"] == vp["seed"]
    assert vp["id"] == "wood"
    assert vp["normal_pattern"] == "wood_grain"
    mapping = horizontal["materials"][0]["detail_mapping"]
    assert mapping["detail_rotation"] == mapping["micro_rotation"] == 0
    assert mapping["rotation"] == .15  # Original source rotation remains untouched.
