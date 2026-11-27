import pytest

from walkthrough.helpers import collision_specs, room_specs, style_mask
from walkthrough.naming import ROOMS, validate_name
from walkthrough.units import blender_to_html


@pytest.fixture
def manifest():
    return {"styles": [{"root_id": f"style{i}", "index": i} for i in range(3)],
            "runtime": {"wall_a_id": "wallA", "camera": {"eye": 5.4},
                        "rooms": [[label, 0, 5, 0, 7] for label in ROOMS.values()],
                        "colliders": [{"bounds": [-3, 5, 4, 9], "group_id": group}
                                      for group in [None, "wallA", "style0", "style1", "style2"]]}}


def test_collisions_preserve_horizontal_bounds_and_style_activation(manifest):
    specs = collision_specs(manifest)
    assert [s["active_style_mask"] for s in specs] == [7, 1, 1, 2, 4]
    for index, spec in enumerate(specs):
        points = [blender_to_html(p) for p in spec["vertices"]]
        assert [min(p[0] for p in points), max(p[0] for p in points),
                min(p[2] for p in points), max(p[2] for p in points)] == pytest.approx([-3, 5, 4, 9])
        assert spec["source_collision_index"] == index
        assert not validate_name(spec["name"])
    with pytest.raises(ValueError, match="visibility group"):
        style_mask(manifest, "not_a_source_group")


def test_room_inventory_and_label_only_hall_extension(manifest):
    specs = room_specs(manifest)
    assert {s["room_id"] for s in specs} == set(ROOMS)
    for spec in specs:
        assert spec["source_bounds"] == [0, 5, 0, 7]
        assert not validate_name(spec["name"])
        assert len(spec["faces"]) == (2 if spec["room_id"] == "hall" else 1)
    hall = next(s for s in specs if s["room_id"] == "hall")
    assert hall["footprints"][1] == [23.5, 26.9, 0.5, 12.8]
