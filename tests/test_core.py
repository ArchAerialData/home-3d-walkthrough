import math
import re

import pytest

from walkthrough import naming, paths, units


def _det(m):
    (a, b, c), (d, e, f), (g, h, i) = m
    return a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)


def _apply(m, p):
    return tuple(sum(m[r][k] * p[k] for k in range(3)) for r in range(3))


def test_foot_is_exact():
    assert units.FT_TO_M == 0.3048
    assert math.isclose(units.ft_to_m(10), 3.048)
    assert math.isclose(units.m_to_ft(units.ft_to_m(39.6)), 39.6)


def test_html_to_blender_axes():
    # html x = north, y = up, z = east  ->  blender X = east, Y = north, Z = up
    assert units.html_to_blender((1, 0, 0)) == (0, units.FT_TO_M, 0)  # north
    assert units.html_to_blender((0, 1, 0)) == (0, 0, units.FT_TO_M)  # up
    assert units.html_to_blender((0, 0, 1)) == (units.FT_TO_M, 0, 0)  # east


def test_rotations_are_proper():
    # no mirroring anywhere in the chain
    assert _det(units.HTML_TO_BLENDER_ROT) == 1
    assert _det(units.BLENDER_TO_GLTF_ROT) == 1


def test_rotation_matrices_match_functions():
    p = (2.0, 3.0, 5.0)
    assert _apply(units.HTML_TO_BLENDER_ROT, p) == tuple(v / units.FT_TO_M for v in units.html_to_blender(p))
    assert _apply(units.BLENDER_TO_GLTF_ROT, p) == units.blender_to_gltf(p)


@pytest.mark.parametrize("p", [(0, 0, 0), (23.9, 6.8, 0.25), (-27.3, 10, 44.6)])
def test_round_trips(p):
    back = units.blender_to_html(units.html_to_blender(p))
    assert all(math.isclose(a, b, abs_tol=1e-9) for a, b in zip(p, back))
    q = units.html_to_blender(p)
    assert units.gltf_to_blender(units.blender_to_gltf(q)) == q


def test_gltf_frame_is_east_up_south():
    assert units.blender_to_gltf((1, 0, 0)) == (1, 0, 0)    # east stays +x
    assert units.blender_to_gltf((0, 0, 1)) == (0, 1, 0)    # up -> +y
    assert units.blender_to_gltf((0, 1, 0)) == (0, 0, -1)   # north -> -z (so +z is south)


@pytest.mark.parametrize("name", [
    "room.primary_bedroom", "door.hall.1.pivot", "door.hall.1.leaf", "door.hall.1.open",
    "wall.ext.3", "window.living.2", "furn.living.sofa", "fix.kitchen.faucet", "cab.kitchen.upper.3",
    "col.wall.ext.3", "cam.kitchen", "spawn.default", "mat.floor.oak",
    "floor.living.1", "ceiling.bedroom_3.2", "roof.1", "trim.entry.1",
    "site.tree", "site.driveway.1", "site.carport.post.2",
    "source.mesh.node_00001", "source.group.node_00002", "source.sprite.node_00003",
    "source.light.node_00004", "source.object.node_00005", "source.camera.node_00006",
    "source.scene.node_00000", "mat.source.material_00001",
])
def test_valid_names(name):
    assert naming.validate_name(name) == []


@pytest.mark.parametrize("name", [
    "Room.Living", "room.attic", "door.hall.pivot", "furn.living", "sofa", "wall.side.1",
    "door.hall.1.pivot ", "mat", "furn.living.Sofa",
    "room.living\n", "mat.floor.oak\n", "source.mesh.node_00001\n",
    "floor.attic.1", "ceiling.attic.2", "trim.attic.1", "floor.living", "roof.main",
    "site.attic.table", "source.mesh", "source.unknown.node_00001", "source.mesh.Node_00001",
])
def test_invalid_names(name):
    assert naming.validate_name(name) != []


def test_door_names():
    assert naming.door_names("hall", 2) == {
        "pivot": "door.hall.2.pivot", "leaf": "door.hall.2.leaf", "clip": "door.hall.2.open"}
    with pytest.raises(ValueError):
        naming.door_names("attic", 1)


def test_unscoped_site_names_are_not_confused_with_room_scoped_items():
    assert naming.classify("site.tree.1") == "site"
    assert naming.classify("site.carport.post.2") == "item"


def test_rooms_match_reference_html():
    html = paths.REFERENCE_HTML.read_text(encoding="utf-8")
    block = re.search(r"rooms=\[(.*?)\];", html, re.S).group(1)
    labels = re.findall(r"\['([^']+)'", block)
    assert sorted(labels) == sorted(naming.ROOMS.values())


def test_styles_match_reference_html():
    html = paths.REFERENCE_HTML.read_text(encoding="utf-8")
    names = re.findall(r"\{name:'([^']+)',layout:\d", html)
    assert names == list(naming.STYLES.values())
