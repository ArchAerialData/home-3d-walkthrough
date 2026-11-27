import math

import pytest

from walkthrough import units, validation as v


IDENTITY = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
# Original Y-up rotation by +90 degrees, nonuniform scale, and translation.
WORLD = [0, 0, -2, 0, 0, 3, 0, 0, 4, 0, 0, 0, 10, 5, -7, 1]


def test_column_major_world_transform():
    assert v.transform_point(WORLD, (1, 2, 3)) == (22, 11, -9)


def test_matrix_conversion_matches_world_point_conversion():
    local = (1, 2, 3)
    expected = units.html_to_blender(v.transform_point(WORLD, local))
    converted = v.transform_point(v.html_matrix_to_blender(WORLD), units.html_to_blender(local))
    assert converted == pytest.approx(expected, abs=1e-12)
    # The stock glTF import rotates (x,y,z) to (x,-z,y). Its extra project
    # conversion must then map imported (x,y,z) to (-y,x,z), scaling feet to m.
    imported = (22, 9, 11)
    corrected = tuple(value * units.FT_TO_M for value in (-imported[1], imported[0], imported[2]))
    assert corrected == pytest.approx(expected, abs=1e-12)


def test_source_vertices_take_precedence_over_loose_world_bounds():
    node = {"matrix_world": WORLD, "geometry": {"positions": [0, 0, 0, 1, 2, 3]},
            "bounds_world": {"min": [-100, -100, -100], "max": [100, 100, 100]}}
    points = v.expected_blender_points(node)
    assert points == (units.html_to_blender((10, 5, -7)), units.html_to_blender((22, 11, -9)))
    bounds = v.expected_blender_bounds(node)
    assert bounds["min"] == units.html_to_blender((10, 5, -9))
    assert bounds["max"] == units.html_to_blender((22, 11, -7))


def test_non_mesh_world_bounds_are_converted_without_reapplying_matrix():
    node = {"matrix_world": WORLD, "bounds_world": {"min": [-1, 2, -3], "max": [4, 5, 6]}}
    assert v.expected_blender_bounds(node) == {
        "min": units.html_to_blender((-1, 2, -3)),
        "max": units.html_to_blender((4, 5, 6)),
    }
    assert v.expected_blender_bounds({"type": "Group", "geometry": None}) is None


def test_bounds_tolerance_detects_layout_change():
    expected = {"min": (0, 0, 0), "max": (1, 2, 3)}
    close = {"min": (0.00005, 0, 0), "max": (1, 2, 3)}
    changed = {"min": (0, 0, 0), "max": (1, 2.001, 3)}
    assert v.compare_bounds(expected, close) == []
    assert v.compare_bounds(expected, changed) == ["bounds max[1] differs by 0.001 m"]
    assert v.compare_bounds(None, None) == []
    assert v.compare_bounds(expected, None)


def test_point_comparison_ignores_splits_order_and_bin_boundaries():
    expected = [(0.000099, 0, 0), (1, 2, 3), (-2, 0, 0)]
    actual = [(-2, 0, 0), (1, 2, 3), (0.000101, 0, 0), (1, 2, 3), (1, 2, 3)]
    assert v.compare_point_sets(expected, actual) == []


def test_point_comparison_checks_both_missing_and_added_geometry():
    expected = [(0, 0, 0), (1, 2, 3)]
    assert len(v.compare_point_sets(expected, [(0, 0, 0), (1, 2.001, 3)])) == 2
    assert "source point" in v.compare_point_sets(expected, [(0, 0, 0)])[0]
    assert "imported point" in v.compare_point_sets(expected, expected + [(4, 5, 6)])[0]
    assert v.compare_point_sets([], []) == []
    assert v.compare_point_sets([], [(0, 0, 0)])


def test_point_comparison_uses_euclidean_distance():
    # Each coordinate is within the limit, but the 3-D distance is not.
    assert v.compare_point_sets([(0, 0, 0)], [(0.00008, 0.00008, 0)])


def test_triangle_comparison_allows_split_seams_reordered_vertices_and_cyclic_indices():
    source = [(0.000099, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
    # Original triangles: ABC, ACD. Imported: CDA, BCA, with a split A seam
    # and a small displacement crossing a spatial-bin boundary.
    actual = [(1, 1, 0), (0, 1, 0), (0.000101, 0, 0),
              (1, 0, 0), (1, 1, 0), (0.000101, 0, 0)]
    assert v.compare_triangle_meshes(source, [0, 1, 2, 0, 2, 3], actual, None) == []


def test_triangle_comparison_catches_rewiring_with_identical_points_and_triangle_counts():
    points = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
    problems = v.compare_triangle_meshes(points, [(0, 1, 2), (0, 2, 3)],
                                         points, [(0, 1, 3), (1, 2, 3)])
    assert problems == ["2 source oriented triangle(s) missing or rewired",
                        "2 unexpected or reversed imported triangle(s)"]


def test_triangle_comparison_preserves_winding():
    points = [(0, 0, 0), (1, 0, 0), (0, 1, 0)]
    assert v.compare_triangle_meshes(points, [0, 1, 2], points, [2, 0, 1]) == []
    assert v.compare_triangle_meshes(points, [0, 1, 2], points, [0, 2, 1])


def test_triangle_comparison_retains_coincident_degenerate_triangle_multiplicity():
    source = [(0, 0, 0), (1e-10, 0, 0), (1, 0, 0)]
    actual = [(0, 0, 0), (1, 0, 0)]
    assert v.compare_triangle_meshes(source, [0, 1, 2, 0, 1, 2],
                                     actual, [0, 0, 1, 0, 0, 1]) == []
    problems = v.compare_triangle_meshes(source, [0, 1, 2, 0, 1, 2], actual, [0, 0, 1])
    assert "triangles changed: 2 -> 1" in problems
    assert "1 source oriented triangle(s) missing or rewired" in problems


def test_triangle_matching_uses_all_source_positions_not_only_cluster_representatives():
    source = [(0, 0, 0), (0.00009, 0, 0), (1, 0, 0)]
    actual = [(0, 0, 0), (0.00011, 0, 0), (1, 0, 0)]
    # Actual vertex 1 is within tolerance of source vertex 1, although its
    # distance from the cluster representative (source vertex 0) is greater.
    assert v.compare_triangle_meshes(source, None, actual, None) == []


def test_triangle_comparison_rejects_moved_vertex_and_invalid_indices():
    points = [(0, 0, 0), (1, 0, 0), (0, 1, 0)]
    moved = [(0, 0, 0), (1.001, 0, 0), (0, 1, 0)]
    assert "no source match" in v.compare_triangle_meshes(points, None, moved, None)[0]
    with pytest.raises(ValueError, match="outside the vertex array"):
        v.compare_triangle_meshes(points, [0, 1, 3], points, None)
    with pytest.raises(ValueError, match="complete triangle triples"):
        v.compare_triangle_meshes(points, [0, 1], points, None)
    assert v.compare_triangle_meshes([], [], [], []) == []


def test_inventory_catches_loss_duplicates_unexpected_nodes_and_parent_change():
    source = [{"source_id": "root", "parent_id": None},
              {"source_id": "a", "parent_id": "root"},
              {"source_id": "b", "parent_id": "root"}]
    assert v.compare_inventory(source, list(reversed(source))) == []
    imported = [source[0], source[1], source[1], {"source_id": "c", "parent_id": "root"}]
    problems = v.compare_inventory(source, imported)
    assert "imported: duplicate source_id 'a' (2 nodes)" in problems
    assert "missing imported source_id 'b'" in problems
    assert "unexpected imported source_id 'c'" in problems
    moved = [source[0], {"source_id": "a", "parent_id": "b"}, source[2]]
    assert v.compare_inventory(source, moved) == ["source_id 'a': parent_id differs"]
    assert v.compare_inventory(source, moved, compare_parents=False) == []


def test_inventory_rejects_invalid_and_duplicate_source_ids():
    problems = v.compare_inventory([{"source_id": "a"}, {"source_id": "a"}], [{}])
    assert "source: duplicate source_id 'a' (2 nodes)" in problems
    assert "imported: 1 node(s) have missing/invalid source_id" in problems


@pytest.mark.parametrize("tolerance", [0, -1, 0.001, math.inf, math.nan])
def test_baseline_tolerance_cannot_be_silently_relaxed(tolerance):
    with pytest.raises(ValueError, match="tolerance"):
        v.compare_point_sets([], [], tolerance_m=tolerance)
    with pytest.raises(ValueError, match="tolerance"):
        v.compare_bounds(None, None, tolerance_m=tolerance)
    with pytest.raises(ValueError, match="tolerance"):
        v.compare_triangle_meshes([], [], [], [], tolerance_m=tolerance)


def test_malformed_geometry_cannot_pass_validation():
    with pytest.raises(ValueError, match="XYZ triples"):
        v.expected_blender_points({"matrix_world": IDENTITY, "geometry": {"positions": [0, 1]}})
    with pytest.raises(ValueError, match="finite"):
        v.compare_point_sets([(math.nan, 0, 0)], [])
    with pytest.raises(ValueError, match="16 values"):
        v.transform_point([], (0, 0, 0))
    with pytest.raises(ValueError, match="affine"):
        v.html_matrix_to_blender([0] * 16)
