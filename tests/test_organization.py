"""Semantic mapping preserves identity and follows source construction evidence."""
from copy import deepcopy

import pytest

from walkthrough.organization import build_organization


def node(source_id, *, kind="Mesh", x=18, z=28, material=True, **updates):
    matrix = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, 0, z, 1]
    result = {"source_id": source_id, "type": kind, "parent_id": "source.scene.000000",
              "matrix_world": matrix, "style_id": None, "roof_member": False,
              "wall_a_member": False, "geometry": {"positions": [0, 0, 0, 1, 0, 0, 0, 1, 0]} if kind == "Mesh" else None,
              "bounds_world": {"min": [x - .5, 0, z - .5], "max": [x + .5, 1, z + .5]} if kind == "Mesh" else None,
              "material_ids": ["mat.source.000000"] if material else []}
    result.update(updates)
    return result


def fixture(meshes=None, frames=None):
    root = node("source.scene.000000", kind="Scene", parent_id=None, material=False)
    meshes = meshes or [node("source.mesh.000001")]
    nodes = [root, *meshes]
    manifest = {"source_sha256": "a" * 64, "seed": 42, "nodes": nodes,
                "styles": [{"id": "oxblood_olive", "root_id": "source.group.000100"}],
                "materials": [{"source_id": "mat.source.000000", "type": "MeshStandardMaterial"}],
                "runtime": {"rooms": [["Living", .67, 14.4, .5, 21], ["Dining", .67, 11.2, 21, 32.1],
                                       ["Kitchen", 14.6, 23.3, 13, 32.1], ["Hall", 23.5, 26.9, 12.8, 21.2],
                                       ["Guest bath", 26.9, 34.2, 10.6, 18.6]],
                            "roof_id": "source.group.000101", "label_id": "source.group.000102",
                            "wall_a_id": "source.group.000103"}}
    provenance = {"source_sha256": manifest["source_sha256"], "seed": 42,
                  "extraction_manifest_sha256": "b" * 64, "replay_validation": {"passed": True},
                  "nodes": [{"source_id": root["source_id"], "frames": []}],
                  "materials": [{"source_id": "mat.source.000000", "source_material_key": "cab",
                                 "source_texture_keys": {"map": ["honey"]}}]}
    for mesh in meshes:
        provenance["nodes"].append({"source_id": mesh["source_id"], "frames": frames or
                                    [{"function": "B", "line": 122, "column": 110},
                                     {"function": "", "line": 276, "column": 1}]})
    return manifest, provenance


def test_complete_mapping_keeps_identity_and_does_not_mutate_geometry_or_inputs():
    manifest, provenance = fixture()
    original = deepcopy((manifest, provenance))
    result = build_organization(manifest, provenance)
    mapped = result["nodes"][1]
    assert mapped["name"] == "cab.kitchen.range_cabinet.000001"
    assert mapped["source_id"] == "source.mesh.000001"
    assert mapped["source_parent_id"] == "source.scene.000000"
    assert mapped["collection_path"] == "fixtures/fixtures.kitchen"
    assert mapped["source_lines"] == [122, 276]
    assert result["materials"][0]["name"] == "mat.honey.shared.000000"
    assert result["statistics"]["geometry_modified"] is False
    assert (manifest, provenance) == original


def test_construction_uses_inner_call_not_outer_iife_end_line():
    manifest, provenance = fixture(frames=[{"function": "B", "line": 122},
                                          {"function": "", "line": 324},
                                          {"function": "", "line": 340}])
    record = build_organization(manifest, provenance)["nodes"][1]
    assert record["source_line"] == 324
    assert record["name"] == "surface.guest_bath_pink_wall.000001"
    assert record["room_id"] == "guest_bath"


def test_style_and_wall_variant_boundaries_survive_organization():
    meshes = [node("source.mesh.000001", style_id="oxblood_olive"),
              node("source.mesh.000002", wall_a_member=True)]
    manifest, provenance = fixture(meshes)
    result = build_organization(manifest, provenance)
    assert result["nodes"][1]["collection_path"] == "style.oxblood_olive/style.oxblood_olive.kitchen"
    assert result["nodes"][2]["collection_path"] == "structure/structure.kitchen_wall_a"
    assert len({item["name"] for item in result["nodes"]}) == 3


def test_fan_room_uses_actual_location_for_combined_living_dining_source_section():
    manifest, provenance = fixture([node("source.mesh.000001", x=7.5, z=24, roof_member=True)],
                                   [{"function": "fan", "line": 259}, {"function": "", "line": 273}])
    record = build_organization(manifest, provenance)["nodes"][1]
    assert record["name"] == "fix.dining.ceiling_fan.000001"
    assert record["collection_path"] == "roof/roof.dining"


def test_unlabeled_hall_gap_is_classified_without_changing_source_geometry():
    manifest, provenance = fixture([node("source.mesh.000001", x=25, z=5)],
                                   [{"function": "wall", "line": 146}, {"function": "", "line": 219}])
    assert build_organization(manifest, provenance)["nodes"][1]["room_id"] == "hall"


def test_door_overrides_reserve_names_and_do_not_replace_source_parent_metadata():
    manifest, provenance = fixture()
    overrides = {"source.mesh.000001": {"name": "door.bedroom_2.1.leaf", "room_id": "bedroom_2",
                                         "category": "door", "item": "leaf", "collection_path": "doors"}}
    record = build_organization(manifest, provenance, overrides)["nodes"][1]
    assert record["name"] == "door.bedroom_2.1.leaf"
    assert record["source_parent_id"] == "source.scene.000000"
    assert record["collection_path"] == "doors"


@pytest.mark.parametrize("change", ["hash", "seed", "replay", "missing", "duplicate"])
def test_refuses_unmatched_or_unvalidated_provenance(change):
    manifest, provenance = fixture()
    if change == "hash": provenance["source_sha256"] = "c" * 64
    if change == "seed": provenance["seed"] = 99
    if change == "replay": provenance["replay_validation"]["passed"] = False
    if change == "missing": provenance["nodes"].pop()
    if change == "duplicate": provenance["nodes"].append(provenance["nodes"][-1])
    with pytest.raises(ValueError):
        build_organization(manifest, provenance)


def test_unknown_physical_construction_fails_instead_of_leaving_generic_mesh_names():
    manifest, provenance = fixture(frames=[{"function": "", "line": 340}])
    with pytest.raises(ValueError, match="Unclassified source mesh"):
        build_organization(manifest, provenance)


def test_unknown_door_override_and_source_identity_replacement_are_rejected():
    manifest, provenance = fixture()
    with pytest.raises(ValueError, match="unknown source IDs"):
        build_organization(manifest, provenance, {"missing": {}})
    with pytest.raises(ValueError, match="immutable source IDs"):
        build_organization(manifest, provenance, {"source.mesh.000001": {"source_id": "changed"}})
