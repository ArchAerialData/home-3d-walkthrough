"""Pure geometry and inventory checks for an unchanged source-scene import.

Source matrices are column-major three.js matrices; source coordinates are feet
in the original HTML frame. Compared points/bounds are Blender ENU meters.
Position comparison ignores vertex ordering and duplicate seam vertices. The
triangle comparison additionally checks winding, connectivity and multiplicity
after identifying coincident positions within the baseline tolerance.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from itertools import product
import math
from numbers import Integral
from typing import Any

from walkthrough.units import FT_TO_M, Vec3, html_to_blender

BASELINE_TOLERANCE_M = 1e-4
Bounds = dict[str, Vec3]
_NEIGHBOR_OFFSETS = tuple(product((-1, 0, 1), repeat=3))


def _numbers(values: Sequence[float], length: int, label: str) -> tuple[float, ...]:
    if len(values) != length:
        raise ValueError(f"{label} must contain {length} values")
    result = tuple(float(value) for value in values)
    if not all(math.isfinite(value) for value in result):
        raise ValueError(f"{label} must contain finite values")
    return result


def _tolerance(value: float) -> float:
    if not math.isfinite(value) or not 0 < value <= BASELINE_TOLERANCE_M:
        raise ValueError(f"tolerance must be positive and at most {BASELINE_TOLERANCE_M} m")
    return value


def transform_point(matrix: Sequence[float], point: Sequence[float]) -> Vec3:
    """Apply a column-major 4x4 matrix, including homogeneous division."""
    m = _numbers(matrix, 16, "matrix")
    x, y, z = _numbers(point, 3, "point")
    w = m[3] * x + m[7] * y + m[11] * z + m[15]
    if w == 0:
        raise ValueError("matrix maps point to zero homogeneous weight")
    return tuple((m[r] * x + m[4 + r] * y + m[8 + r] * z + m[12 + r]) / w
                 for r in range(3))


def html_matrix_to_blender(matrix: Sequence[float]) -> tuple[float, ...]:
    """Convert an affine transform between local/world HTML and Blender frames.

Returns C M C^-1: both its input and output points use Blender ENU meters.
This is appropriate after local mesh vertices have also been converted with C
(`html_to_blender`). It is not the C M transform for unconverted local vertices.
"""
    m = _numbers(matrix, 16, "matrix")
    if any(abs(m[i]) > 1e-12 for i in (3, 7, 11)) or abs(m[15] - 1) > 1e-12:
        raise ValueError("world matrix must be affine")
    axes = (2, 0, 1)
    result = [0.0] * 16
    for col, source_col in enumerate(axes):
        for row, source_row in enumerate(axes):
            result[col * 4 + row] = m[source_col * 4 + source_row]
    for row, source_row in enumerate(axes):
        result[12 + row] = m[12 + source_row] * FT_TO_M
    result[15] = 1.0
    return tuple(result)


def expected_blender_points(node: Mapping[str, Any]) -> tuple[Vec3, ...]:
    """Convert a manifest node's local geometry to world-space Blender points."""
    geometry = node.get("geometry") or {}
    positions = geometry.get("positions", [])
    if len(positions) % 3:
        raise ValueError("geometry.positions must contain complete XYZ triples")
    if not positions:
        return ()
    matrix = node["matrix_world"]
    return tuple(html_to_blender(transform_point(matrix, positions[i:i + 3]))
                 for i in range(0, len(positions), 3))


def bounds_from_points(points: Iterable[Sequence[float]]) -> Bounds | None:
    """Return axis-aligned min/max bounds, or None for no geometry."""
    values = [_numbers(point, 3, "point") for point in points]
    if not values:
        return None
    return {"min": tuple(min(point[axis] for point in values) for axis in range(3)),
            "max": tuple(max(point[axis] for point in values) for axis in range(3))}


def expected_blender_bounds(node: Mapping[str, Any]) -> Bounds | None:
    """Bound transformed vertices; use captured world bounds for non-mesh nodes."""
    points = expected_blender_points(node)
    if points:
        return bounds_from_points(points)
    bounds = node.get("bounds_world")
    if bounds is None:
        return None
    minimum = _numbers(bounds["min"], 3, "bounds min")
    maximum = _numbers(bounds["max"], 3, "bounds max")
    if any(lo > hi for lo, hi in zip(minimum, maximum)):
        raise ValueError("bounds min exceeds max")
    return bounds_from_points(html_to_blender(corner) for corner in product(*zip(minimum, maximum)))


def compare_bounds(expected: Mapping[str, Sequence[float]] | None,
                   actual: Mapping[str, Sequence[float]] | None,
                   tolerance_m: float = BASELINE_TOLERANCE_M) -> list[str]:
    """Compare min/max coordinates with a maximum absolute tolerance in meters."""
    tolerance_m = _tolerance(tolerance_m)
    if expected is None or actual is None:
        return [] if expected is actual else ["geometry bounds missing or unexpectedly present"]
    problems = []
    for edge in ("min", "max"):
        left = _numbers(expected[edge], 3, f"expected bounds {edge}")
        right = _numbers(actual[edge], 3, f"actual bounds {edge}")
        for axis, (a, b) in enumerate(zip(left, right)):
            if abs(a - b) > tolerance_m:
                problems.append(f"bounds {edge}[{axis}] differs by {abs(a - b):.9g} m")
    return problems


def compare_point_sets(expected: Iterable[Sequence[float]], actual: Iterable[Sequence[float]],
                       tolerance_m: float = BASELINE_TOLERANCE_M) -> list[str]:
    """Require every unique point in either set to have a nearby counterpart.

    Neighboring spatial bins avoid rounding-boundary false failures. Matching
    uses Euclidean distance and permits split/duplicated export vertices; no
    vertex ordering or one-to-one correspondence is assumed.
    """
    tolerance_m = _tolerance(tolerance_m)
    left = set(_numbers(point, 3, "expected point") for point in expected)
    right = set(_numbers(point, 3, "actual point") for point in actual)
    if left == right:
        return []

    def key(point):
        return tuple(math.floor(value / tolerance_m) for value in point)

    def unmatched(source, target):
        bins = defaultdict(list)
        for point in target:
            bins[key(point)].append(point)
        count = 0
        for point in source:
            cell = key(point)
            found = any(math.dist(point, candidate) <= tolerance_m
                        for offset in product((-1, 0, 1), repeat=3)
                        for candidate in bins.get(tuple(a + b for a, b in zip(cell, offset)), ()))
            count += not found
        return count

    missing = unmatched(left, right)
    extra = unmatched(right, left)
    problems = []
    if missing:
        problems.append(f"{missing} source point(s) have no imported match within {tolerance_m:g} m")
    if extra:
        problems.append(f"{extra} imported point(s) have no source match within {tolerance_m:g} m")
    return problems


def _triangle_indices(indices: Iterable[Any] | None, vertex_count: int,
                      label: str) -> list[tuple[int, int, int]]:
    """Normalize flat or triple indices; None describes non-indexed triangles."""
    values = list(range(vertex_count)) if indices is None else list(indices)
    if not values:
        return []
    if isinstance(values[0], Integral):
        if len(values) % 3:
            raise ValueError(f"{label} indices must contain complete triangle triples")
        triples = [values[i:i + 3] for i in range(0, len(values), 3)]
    else:
        triples = values
    result = []
    for triangle in triples:
        if not isinstance(triangle, Sequence) or len(triangle) != 3:
            raise ValueError(f"{label} indices must contain complete triangle triples")
        if any(not isinstance(index, Integral) or isinstance(index, bool)
               or index < 0 or index >= vertex_count for index in triangle):
            raise ValueError(f"{label} triangle index is invalid or outside the vertex array")
        result.append(tuple(int(index) for index in triangle))
    return result


def compare_triangle_meshes(expected_points: Iterable[Sequence[float]],
                            expected_indices: Iterable[Any] | None,
                            actual_points: Iterable[Sequence[float]],
                            actual_indices: Iterable[Any] | None,
                            tolerance_m: float = BASELINE_TOLERANCE_M) -> list[str]:
    """Compare oriented triangle multisets in world-space Blender meters.

    Indices may be flat, XYZ-index triples, or None for non-indexed geometry.
    Split seam vertices and triangle ordering do not matter. Cyclic rotations
    of a triangle match, but reversing its winding does not. Coincident source
    positions are clustered within tolerance; each imported vertex maps through
    its nearest source position using neighboring spatial bins, avoiding
    quantization-boundary false failures. Duplicate/degenerate triangle counts
    are retained. Connectivity below the positional tolerance is intentionally
    indistinguishable. UVs, normals and material assignments are separate checks.
    """
    tolerance_m = _tolerance(tolerance_m)
    expected = [_numbers(point, 3, "expected point") for point in expected_points]
    actual = [_numbers(point, 3, "actual point") for point in actual_points]
    source_triangles = _triangle_indices(expected_indices, len(expected), "source")
    imported_triangles = _triangle_indices(actual_indices, len(actual), "imported")
    bins = defaultdict(list)
    representatives = []
    source_cache = {}

    def cell(point):
        return (math.floor(point[0] / tolerance_m), math.floor(point[1] / tolerance_m),
                math.floor(point[2] / tolerance_m))

    def nearest(point):
        key = cell(point)
        best_id = None
        best_distance = tolerance_m
        for dx, dy, dz in _NEIGHBOR_OFFSETS:
            for candidate_id in bins.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                distance = math.dist(point, representatives[candidate_id])
                if distance <= best_distance:
                    if distance < best_distance or best_id is None or candidate_id < best_id:
                        best_id, best_distance = candidate_id, distance
        return best_id

    source_ids = []
    for point in expected:
        if point not in source_cache:
            identity = nearest(point)
            if identity is None:
                identity = len(representatives)
                representatives.append(point)
                bins[cell(point)].append(identity)
            source_cache[point] = identity
        source_ids.append(source_cache[point])

    # Retain all distinct original positions for imported matching. Looking up
    # only cluster representatives would falsely reject an imported point near
    # the far edge of a cluster despite matching an actual source vertex.
    source_bins = defaultdict(list)
    for point, identity in source_cache.items():
        source_bins[cell(point)].append((point, identity))

    def nearest_source(point):
        key = cell(point)
        best_id = None
        best_distance = tolerance_m
        for dx, dy, dz in _NEIGHBOR_OFFSETS:
            for candidate, candidate_id in source_bins.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                distance = math.dist(point, candidate)
                if distance <= best_distance:
                    if distance < best_distance or best_id is None or candidate_id < best_id:
                        best_id, best_distance = candidate_id, distance
        return best_id

    imported_cache = {}
    imported_ids = []
    for point in actual:
        if point not in imported_cache:
            imported_cache[point] = source_cache.get(point)
            if imported_cache[point] is None:
                imported_cache[point] = nearest_source(point)
        imported_ids.append(imported_cache[point])

    problems = []
    if len(source_triangles) != len(imported_triangles):
        problems.append(f"triangles changed: {len(source_triangles)} -> {len(imported_triangles)}")
    unmatched = sum(identity is None for identity in imported_cache.values())
    if unmatched:
        problems.append(f"{unmatched} imported triangle vertex position(s) have no source match "
                        f"within {tolerance_m:g} m")
        return problems

    def oriented_counts(triangles, identities):
        result = Counter()
        for first, second, third in triangles:
            a, b, c = identities[first], identities[second], identities[third]
            result[min((a, b, c), (b, c, a), (c, a, b))] += 1
        return result

    source_counts = oriented_counts(source_triangles, source_ids)
    imported_counts = oriented_counts(imported_triangles, imported_ids)
    missing = sum((source_counts - imported_counts).values())
    extra = sum((imported_counts - source_counts).values())
    if missing:
        problems.append(f"{missing} source oriented triangle(s) missing or rewired")
    if extra:
        problems.append(f"{extra} unexpected or reversed imported triangle(s)")
    return problems


def compare_inventory(expected_nodes: Iterable[Mapping[str, Any]],
                      imported_nodes: Iterable[Mapping[str, Any]], *,
                      compare_parents: bool = True) -> list[str]:
    """Check unique source IDs, missing/extra nodes and recorded source parents.

    Imported records carry source_id and parent_id in the original source-ID
    namespace. They need not use Blender's raw parent names or object types.
    """
    expected, imported = list(expected_nodes), list(imported_nodes)
    problems = []
    indexes = []
    for label, nodes in (("source", expected), ("imported", imported)):
        valid = [node for node in nodes if isinstance(node.get("source_id"), str) and node["source_id"]]
        if len(valid) != len(nodes):
            problems.append(f"{label}: {len(nodes) - len(valid)} node(s) have missing/invalid source_id")
        counts = Counter(node["source_id"] for node in valid)
        for source_id, count in sorted(counts.items()):
            if count > 1:
                problems.append(f"{label}: duplicate source_id {source_id!r} ({count} nodes)")
        indexes.append({node["source_id"]: node for node in valid})
    left, right = indexes
    for source_id in sorted(left.keys() - right.keys()):
        problems.append(f"missing imported source_id {source_id!r}")
    for source_id in sorted(right.keys() - left.keys()):
        problems.append(f"unexpected imported source_id {source_id!r}")
    if compare_parents:
        for source_id in sorted(left.keys() & right.keys()):
            if left[source_id].get("parent_id") != right[source_id].get("parent_id"):
                problems.append(f"source_id {source_id!r}: parent_id differs")
    return problems
