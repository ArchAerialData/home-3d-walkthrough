"""Botanical geometry stays bounded, deterministic and suitable for opaque glTF."""
from collections import Counter
import math

import pytest

from walkthrough.botany import generate_branch, generate_canopy


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def assert_mesh_contract(mesh):
    vertices, faces = mesh['vertices'], mesh['faces']
    assert len(vertices) == len(mesh['uvs']) == len(mesh['colors'])
    assert len(faces) == len(mesh['material_indices'])
    assert all(math.isfinite(x) for point in vertices for x in point)
    assert all(0 <= x <= 1 for uv in mesh['uvs'] for x in uv)
    assert all(0 <= x <= 1 for rgba in mesh['colors'] for x in rgba)
    assert all(rgba[3] == 1 for rgba in mesh['colors'])
    material_vertices = {0: set(), 1: set()}
    for face, material in zip(faces, mesh['material_indices']):
        assert len(face) == len(set(face)) == 3
        assert all(0 <= i < len(vertices) for i in face)
        a, b, c = (vertices[i] for i in face)
        normal = cross(sub(b, a), sub(c, a))
        assert dot(normal, normal) > 1e-24
        material_vertices[material].update(face)
    assert not material_vertices[0] & material_vertices[1]


@pytest.mark.parametrize('kind,leaves,triangles', [('tree', 1000, 14240), ('indoor', 16, 464)])
def test_seeded_mesh_contract_and_phone_triangle_budget(kind, leaves, triangles):
    mesh = generate_canopy((-1, -1, -1), (1, 1, 1), kind, 123)
    assert_mesh_contract(mesh)
    assert mesh['metrics']['leaf_count'] == leaves
    assert mesh['metrics']['leaf_triangles'] == leaves*10
    assert mesh['metrics']['triangle_count'] == triangles
    assert mesh['metrics']['branch_origin'] == (0, 0, -.6)
    assert mesh['metrics']['double_sided_leaves_required']
    assert mesh == generate_canopy((-1, -1, -1), (1, 1, 1), kind, 123)
    other = generate_canopy((-1, -1, -1), (1, 1, 1), kind, 124)
    assert mesh['vertices'] != other['vertices']
    assert mesh['metrics']['bounds_min'] == pytest.approx(other['metrics']['bounds_min'])


@pytest.mark.parametrize('kind', ['tree', 'indoor'])
@pytest.mark.parametrize('up_axis', [0, 1, 2])
def test_ellipsoid_limits_center_and_envelope_hold_in_translated_anisotropic_frame(kind, up_axis):
    minimum, maximum = (-2., 5., -.3), (4., 7., .9)
    center = tuple((a+b)/2 for a, b in zip(minimum, maximum))
    half = tuple((b-a)/2 for a, b in zip(minimum, maximum))
    for seed in (3, 19):
        mesh = generate_canopy(minimum, maximum, kind, seed, up_axis=up_axis)
        assert mesh['metrics']['extent_ratios'] == pytest.approx((.98, .98, .98))
        assert mesh['metrics']['center_error'] == pytest.approx((0, 0, 0), abs=1e-12)
        for p in mesh['vertices']:
            assert all(minimum[i] <= p[i] <= maximum[i] for i in range(3))
            assert sum(((p[i]-center[i])/half[i])**2 for i in range(3)) <= .98**2 + 1e-12
        expected_origin = list(center)
        expected_origin[up_axis] -= .6*half[up_axis]
        assert mesh['metrics']['branch_origin'] == pytest.approx(expected_origin)


def test_each_leaf_has_opaque_shaped_boundary_cup_and_consistent_atlas_variant():
    mesh = generate_canopy((-1,)*3, (1,)*3, 'indoor', 765)
    assert mesh['leaf_ranges'] == mesh['leaves']
    assert {leaf['color_variant'] for leaf in mesh['leaf_ranges']} == {0, 1, 2}
    for leaf in mesh['leaves']:
        faces = mesh['faces'][leaf['face_start']:leaf['face_start']+leaf['face_count']]
        vertex_set = set(range(leaf['vertex_start'], leaf['vertex_start']+leaf['vertex_count']))
        assert {v for face in faces for v in face} == vertex_set
        assert all(value == 0 for value in mesh['material_indices'][leaf['face_start']:leaf['face_start']+leaf['face_count']])
        edges = Counter(tuple(sorted((face[i], face[(i+1)%3]))) for face in faces for i in range(3))
        assert sum(count == 1 for count in edges.values()) == 10
        assert set(edges.values()) == {1, 2}
        # Blade is a real folded surface, rather than a flat rectangular card.
        p = [mesh['vertices'][leaf['vertex_start']+i] for i in (0, 3, 7, 10)]
        normal = cross(sub(p[1], p[0]), sub(p[2], p[0]))
        assert abs(dot(normal, sub(p[3], p[0]))) > 1e-7
        assert leaf['length'] > .25


def test_branch_taper_uv_seam_closed_caps_and_outward_winding():
    mesh = generate_branch([(2, 3, 0), (2, 3, 1)], [.2, .05], sides=6)
    assert_mesh_contract(mesh)
    assert set(mesh['material_indices']) == {1}
    assert set(mesh['colors']) == {(1, 1, 1, 1)}
    assert mesh['vertices'][0] == pytest.approx(mesh['vertices'][6])
    assert mesh['uvs'][0] == (0, 0) and mesh['uvs'][6] == (1, 0)
    radii = [math.dist(mesh['vertices'][offset], center) for offset, center in ((0, (2, 3, 0)), (7, (2, 3, 1)))]
    assert radii == pytest.approx([.2, .05])
    volume = sum(dot(mesh['vertices'][a], cross(mesh['vertices'][b], mesh['vertices'][c]))/6 for a, b, c in mesh['faces'])
    assert volume > 0
    # Count edges using geometric vertices, closing the duplicated UV seam.
    rounded = [tuple(round(c, 10) for c in p) for p in mesh['vertices']]
    edges = Counter(tuple(sorted((rounded[face[i]], rounded[face[(i+1)%3]]))) for face in mesh['faces'] for i in range(3))
    assert set(edges.values()) == {2}


def test_external_branch_origin_is_reported_after_bounded_projection():
    mesh = generate_canopy((-1,)*3, (1,)*3, 'indoor', 9, branch_origin=(0, 0, -3))
    assert mesh['metrics']['branch_origin_projected']
    assert mesh['metrics']['branch_origin'] == pytest.approx((0, 0, -.9))
    assert_mesh_contract(mesh)


@pytest.mark.parametrize('minimum,maximum,kind,seed,kwargs', [
    ((0, 0, 0), (0, 1, 1), 'tree', 1, {}),
    ((0, 0, 0), (1, math.inf, 1), 'tree', 1, {}),
    ((0, 0, 0), (1, 1, 1), 'sphere', 1, {}),
    ((0, 0, 0), (1, 1, 1), 'tree', 'unstable', {}),
    ((0, 0, 0), (1, 1, 1), 'tree', 1, {'up_axis': 3}),
])
def test_invalid_canopy_inputs_fail_before_generating(minimum, maximum, kind, seed, kwargs):
    with pytest.raises(ValueError):
        generate_canopy(minimum, maximum, kind, seed, **kwargs)


@pytest.mark.parametrize('points,radii,sides', [
    ([(0, 0, 0)], [.1], 6),
    ([(0, 0, 0), (0, 0, 0)], [.1, .1], 6),
    ([(0, 0, 0), (0, 0, 1)], [.1, 0], 6),
    ([(0, 0, 0), (0, 0, 1)], [.1, .1], 2),
    ([(0, 0, 0), (0, 0, 1), (0, 0, 0)], [.1, .1, .1], 6),
])
def test_invalid_branch_inputs_reject_unusable_tubes(points, radii, sides):
    with pytest.raises(ValueError):
        generate_branch(points, radii, sides=sides)
