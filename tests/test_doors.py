from itertools import product

import pytest

from walkthrough import doors


IDENTITY = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]


def source_box(center, dimensions):
    points = [tuple(center[i] + signs[i] * dimensions[i] / 2 for i in range(3))
              for signs in product((-1, 1), repeat=3)]
    return {"type": "Mesh", "matrix_world": IDENTITY,
            "geometry": {"positions": [value for point in points for value in point]}}


def test_project_positive_rotation_and_reverse_are_consistent():
    assert doors.rotate_html_point((0, 3, 2), (0, 0, 0), 90) == pytest.approx((2, 3, 0))
    point, hinge = (13, 4, -7), (10, 0, -2)
    closed = doors.rotate_html_point(point, hinge, -90)
    assert doors.rotate_html_point(closed, hinge, 90) == pytest.approx(point)


@pytest.mark.parametrize("definition", doors.DOOR_DEFINITIONS)
def test_all_source_slabs_close_within_opening_and_preserve_original_open_points(definition):
    leaf = source_box(definition["center"], definition["dimensions"])
    nodes = {definition["leaf"]: leaf}
    if definition.get("glass"):
        nodes[definition["glass"]] = source_box((definition["center"][0], 3.5, 2.05), (.16, 5.2, 1.9))
    spec = doors.derive_door(definition, nodes)
    assert abs(spec["open_deg"]) == 90
    assert min(spec["closed_clearances_ft"].values()) >= -1e-10
    for actual, expected in zip(doors.endpoint_points(leaf, spec, 1), doors.html_world_points(leaf)):
        assert actual == pytest.approx(expected)
    assert spec["source_hinge_gap_ft"] == pytest.approx(.1 if definition.get("glass") else .05)


def test_french_pair_meets_without_overlap_and_glass_moves_with_each_leaf():
    results = []
    for definition in doors.DOOR_DEFINITIONS[:2]:
        nodes = {definition["leaf"]: source_box(definition["center"], definition["dimensions"]),
                 definition["glass"]: source_box((definition["center"][0], 3.5, 2.05), (.16, 5.2, 1.9))}
        spec = doors.derive_door(definition, nodes)
        results.append(spec)
        leaf, glass = (part["closed_bounds_html"] for part in spec["components"])
        assert leaf["min"][0] < glass["min"][0] < glass["max"][0] < leaf["max"][0]
    assert results[0]["components"][0]["closed_bounds_html"]["max"][0] == pytest.approx(18.18)
    assert results[1]["components"][0]["closed_bounds_html"]["min"][0] == pytest.approx(18.22)
    assert results[0]["open_deg"] == -results[1]["open_deg"]


def test_source_anchor_and_inventory_provenance_fail_closed():
    definition = doors.DOOR_DEFINITIONS[2]
    moved = source_box((24, 3.4, -1.3), definition["dimensions"])
    with pytest.raises(ValueError, match="recorded anchor"):
        doors.derive_door(definition, {definition["leaf"]: moved})
    with pytest.raises(ValueError, match="HTML hash"):
        doors.build_door_inventory({"source_sha256": "changed", "nodes": []})


def test_invalid_animation_fraction_is_rejected():
    with pytest.raises(ValueError, match="between zero and one"):
        doors.endpoint_points({}, {}, 1.01)
