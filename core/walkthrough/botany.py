"""Deterministic opaque botanical meshes; no Blender or third-party dependency.

``generate_canopy`` replaces one existing foliage volume in that object's local
frame. Its sparse branch/leaf geometry occupies 98% of each original half-extent,
with every vertex inside the corresponding ellipsoid. Keep the object's matrix.
Leaves are curved open surfaces: use an opaque, double-sided leaf material.

UVs are per vertex: leaves use blade width U / base-to-tip V; bark uses tube
circumference U / branch-length V. Face material labels (0 leaf, 1 bark) are
provided for atlas packing, not a requirement to create separate primitives.
Leaf and bark vertex sets are disjoint. Colors are linear RGBA multipliers.
"""
from __future__ import annotations

import math
import random


GENERATOR_VERSION = 1
_LIMIT = 0.98
_TAU = 2.0 * math.pi


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _mul(a, k):
    return tuple(x * k for x in a)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def _length(a):
    return math.sqrt(_dot(a, a))


def _unit(a):
    length = _length(a)
    if length < 1e-12:
        raise ValueError('A direction or branch segment must have nonzero length')
    return _mul(a, 1.0 / length)


def _lerp(a, b, t):
    return _add(_mul(a, 1-t), _mul(b, t))


def _point(value, name):
    if len(value) != 3 or not all(math.isfinite(v) for v in value):
        raise ValueError(f'{name} must have three finite coordinates')
    return tuple(float(v) for v in value)


def _basis(direction):
    direction = _unit(direction)
    reference = (0.0, 0.0, 1.0) if abs(direction[2]) < .9 else (0.0, 1.0, 0.0)
    across = _unit(_cross(reference, direction))
    return across, _unit(_cross(direction, across))


def _empty():
    return {'vertices': [], 'faces': [], 'uvs': [], 'colors': [],
            'material_indices': [], 'leaves': [], 'branches': []}


def _vertex(mesh, point, uv, color):
    index = len(mesh['vertices'])
    mesh['vertices'].append(tuple(point))
    mesh['uvs'].append(tuple(uv))
    mesh['colors'].append(tuple(color))
    return index


def _face(mesh, a, b, c, material):
    mesh['faces'].append((a, b, c))
    mesh['material_indices'].append(material)


def _tube(mesh, points, radii, sides):
    """Closed tapered tube with a UV seam; transported frames avoid tube twists."""
    first_vertex, first_face = len(mesh['vertices']), len(mesh['faces'])
    lengths = [0.0]
    for a, b in zip(points, points[1:]):
        lengths.append(lengths[-1] + _length(_sub(b, a)))
    previous_across = None
    rings = []
    for i, (point, radius) in enumerate(zip(points, radii)):
        if i == 0:
            tangent = _unit(_sub(points[1], point))
        elif i == len(points)-1:
            tangent = _unit(_sub(point, points[i-1]))
        else:
            tangent = _unit(_add(_unit(_sub(point, points[i-1])), _unit(_sub(points[i+1], point))))
        if previous_across is None:
            across, around = _basis(tangent)
        else:
            projected = _sub(previous_across, _mul(tangent, _dot(previous_across, tangent)))
            across, around = (_unit(projected), None) if _length(projected) > 1e-8 else _basis(tangent)
            around = _unit(_cross(tangent, across))
        previous_across = across
        ring = []
        for j in range(sides+1):
            angle = _TAU*j/sides
            radial = _add(_mul(across, math.cos(angle)), _mul(around, math.sin(angle)))
            ring.append(_vertex(mesh, _add(point, _mul(radial, radius)),
                                (j/sides, lengths[i]/lengths[-1]), (1., 1., 1., 1.)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for j in range(sides):
            _face(mesh, a[j], a[j+1], b[j+1], 1)
            _face(mesh, a[j], b[j+1], b[j], 1)
    for ring, point, v, reverse in ((rings[0], points[0], 0., True), (rings[-1], points[-1], 1., False)):
        center = _vertex(mesh, point, (.5, v), (1., 1., 1., 1.))
        for j in range(sides):
            _face(mesh, center, ring[j+1] if reverse else ring[j], ring[j] if reverse else ring[j+1], 1)
    mesh['branches'].append({'vertex_start': first_vertex, 'vertex_count': len(mesh['vertices'])-first_vertex,
                             'face_start': first_face, 'face_count': len(mesh['faces'])-first_face,
                             'points': [tuple(p) for p in points], 'radii': list(radii)})


def _leaf(mesh, base, direction, length, width, roll, rng, *, kind, anchor=False):
    """Ten triangles form a cupped, folded blade with an opaque pointed outline."""
    direction = _unit(direction)
    across, normal = _basis(direction)
    across, normal = (_add(_mul(across, math.cos(roll)), _mul(normal, math.sin(roll))),
                      _add(_mul(normal, math.cos(roll)), _mul(across, -math.sin(roll))))
    # The midrib stands above the margins; the blade arches in its length too.
    cup = .075 if kind == 'tree' else .13
    ridge = .025 if kind == 'tree' else .045
    profile = ((0., 0.), (.20, .60), (.42, 1.), (.67, .83), (.84, .47), (1., 0.),
               (.84, -.47), (.67, -.83), (.42, -1.), (.20, -.60))
    if kind == 'tree':
        # Slightly lobed margins. Variation changes each blade, not scene RNG.
        profile = tuple((v, u * (rng.uniform(.90, 1.0) if u else 1)) for v, u in profile)
    positions, uvs = [], []
    for v, u in (*profile, (.48, 0.)):
        height = math.sin(math.pi*v) * (cup + (ridge if u == 0 and 0 < v < 1 else 0))
        offset = _add(_add(_mul(direction, length*v), _mul(across, width*u*.5)), _mul(normal, height*length))
        positions.append(_add(base, offset))
        uvs.append((.5+.5*u, v))
    # Uniformly shorten a complete blade at the envelope, never clip individual
    # vertices into flattened/degenerate triangles. Anchors end at the envelope.
    scale = 1.0
    for point in positions:
        delta = _sub(point, base)
        a, b = _dot(delta, delta), 2*_dot(base, delta)
        c = _dot(base, base) - _LIMIT*_LIMIT
        if a and _dot(point, point) > _LIMIT*_LIMIT + 1e-14:
            scale = min(scale, max(0., (-b + math.sqrt(max(0., b*b-4*a*c)))/(2*a)))
    if scale <= 1e-5:
        raise ValueError('Leaf attachment lies outside the canopy envelope')
    positions = [_add(base, _mul(_sub(point, base), scale)) for point in positions]
    first_vertex, first_face = len(mesh['vertices']), len(mesh['faces'])
    tint = rng.choice(((.91, .99, .87), (.84, .96, .81), (.97, 1., .91), (.88, .97, .85)))
    variation = rng.uniform(.91, 1.)
    for point, uv in zip(positions, uvs):
        shade = (.88 + .12*uv[1]) * variation
        _vertex(mesh, point, uv, (*[min(1., c*shade) for c in tint], 1.))
    center = first_vertex+10
    for i in range(10):
        # Reverse the boundary traversal so blade fronts face +normal.
        _face(mesh, center, first_vertex+(i+1)%10, first_vertex+i, 0)
    mesh['leaves'].append({'vertex_start': first_vertex, 'vertex_count': 11,
                           'face_start': first_face, 'face_count': 10,
                           'base': tuple(base), 'tip': positions[5],
                           'length': length*scale, 'anchor': anchor,
                           'color_variant': rng.randrange(3)})


def _curved_path(a, b, bend, steps=4):
    return [_add(_lerp(a, b, t), _mul(bend, math.sin(math.pi*t)))
            for t in (i/(steps-1) for i in range(steps))]


def _tree(mesh, origin, rng):
    fork = (rng.uniform(-.06, .06), rng.uniform(-.06, .06), -.22)
    _tube(mesh, _curved_path(origin, fork, (.025, -.02, .0)), [.030, .027, .023, .020], 6)
    primary_tips = []
    golden = math.pi*(3-math.sqrt(5))
    twig_number = 0
    for i in range(20):
        z = 1 - 2*(i+.5)/20
        angle = golden*i + rng.uniform(-.13, .13)
        radial = math.sqrt(1-z*z)
        direction = (radial*math.cos(angle), radial*math.sin(angle), z)
        across, normal = _basis(direction)
        primary = _mul(direction, rng.uniform(.43, .55))
        primary_tips.append(primary)
        path = _curved_path(fork, primary, _mul(normal, rng.uniform(-.04, .04)))
        _tube(mesh, path, [.018, .014, .010, .006], 5)
        for j in range(5):
            azimuth = _TAU*j/5 + rng.uniform(-.3, .3)
            spread = _add(_mul(across, math.cos(azimuth)*.31), _mul(normal, math.sin(azimuth)*.31))
            tip_direction = _unit(_add(direction, spread))
            tip = _mul(tip_direction, rng.uniform(.78, .86))
            start = _lerp(path[2], primary, .40 + .12*j)
            bend = _mul(across, rng.uniform(-.035, .035))
            twig = _curved_path(start, tip, bend)
            _tube(mesh, twig, [.0055, .0045, .0032, .0015], 4)
            # 994 clustered blades plus six terminal envelope blades = 1,000.
            count = 10 if twig_number < 94 else 9
            twig_number += 1
            tangent = _unit(_sub(tip, start))
            side, lift = _basis(tangent)
            for k in range(count):
                t = .17 + .78*k/max(1, count-1)
                base = _add(_lerp(start, tip, t), _mul(bend, math.sin(math.pi*t)))
                angle = golden*k + rng.uniform(-.18, .18)
                lateral = _add(_mul(side, math.cos(angle)), _mul(lift, math.sin(angle)))
                leaf_direction = _unit(_add(_add(_mul(tangent, .52), _mul(lateral, .78)), (0., 0., .14)))
                length = rng.uniform(.105, .17)
                _leaf(mesh, base, leaf_direction, length, length*rng.uniform(.46, .66),
                      rng.uniform(-.55, .55), rng, kind='tree')
    for direction in _cardinals():
        base = _mul(direction, .82)
        parent = min(primary_tips, key=lambda p: _length(_sub(p, base)))
        _tube(mesh, _curved_path(parent, base, (0., 0., .015)), [.004, .003, .002, .001], 4)
        _leaf(mesh, base, direction, .16, .085, rng.uniform(-.3, .3), rng, kind='tree', anchor=True)


def _cardinals():
    return [tuple(sign if i == axis else 0. for i in range(3)) for axis in range(3) for sign in (-1., 1.)]


def _indoor(mesh, origin, rng):
    stem_top = (.025, -.025, .24)
    stem = _curved_path(origin, stem_top, (.045, -.015, 0.))
    _tube(mesh, stem, [.026, .022, .016, .010], 6)
    # A directed rosette, with blades attached to actual petioles. The explicit
    # cardinal tips retain the original silhouette envelope while the remaining
    # leaves fill its inclined tiers instead of floating as random confetti.
    targets = [tuple(p) for p in _cardinals()]
    golden = math.pi*(3-math.sqrt(5))
    for i in range(10):
        angle = i*golden + rng.uniform(-.16, .16)
        z = rng.uniform(-.42, .62)
        r = math.sqrt(1-z*z)
        targets.append((r*math.cos(angle), r*math.sin(angle), z))
    for i, direction in enumerate(targets):
        t = .28 + .65*((i*7)%16)/15
        stem_base = _add(_lerp(origin, stem_top, t), _mul((.045, -.015, 0.), math.sin(math.pi*t)))
        target = _mul(direction, _LIMIT if i < 6 else rng.uniform(.83, .94))
        petiole_tip = _lerp(stem_base, target, rng.uniform(.14, .23))
        # Short petioles need only one tapered segment; curvature belongs to the
        # larger blade and main stem. This keeps each indoor lobe at 464 tris.
        petiole = [stem_base, petiole_tip]
        _tube(mesh, petiole, [.009, .006, .003], 4)
        vector = _sub(target, petiole_tip)
        length = _length(vector)
        _leaf(mesh, petiole_tip, vector, length, length*rng.uniform(.36, .50),
              rng.uniform(-.32, .32), rng, kind='indoor', anchor=i < 6)


def _finish(mesh, kind, seed, bounds_min=None, bounds_max=None):
    vertices = mesh['vertices']
    minimum = tuple(min(p[i] for p in vertices) for i in range(3))
    maximum = tuple(max(p[i] for p in vertices) for i in range(3))
    mesh['metrics'] = {'generator_version': GENERATOR_VERSION, 'kind': kind, 'seed': seed,
                       'vertex_count': len(vertices), 'triangle_count': len(mesh['faces']),
                       'leaf_count': len(mesh['leaves']), 'branch_count': len(mesh['branches']),
                       'leaf_triangles': mesh['material_indices'].count(0),
                       'branch_triangles': mesh['material_indices'].count(1),
                       'bounds_min': minimum, 'bounds_max': maximum}
    mesh['leaf_ranges'] = mesh['leaves']
    if bounds_min is not None:
        mesh['metrics']['extent_ratios'] = tuple((maximum[i]-minimum[i])/(bounds_max[i]-bounds_min[i]) for i in range(3))
        mesh['metrics']['center_error'] = tuple((minimum[i]+maximum[i]-bounds_min[i]-bounds_max[i])*.5 for i in range(3))
    return mesh


def generate_canopy(bounds_min, bounds_max, kind, seed, branch_origin=None, *, up_axis=2):
    """Return leaf/branch triangles inside the original local ellipsoid.

    ``kind`` is ``'tree'`` (1,000 small oak-like blades) or ``'indoor'`` (16 broad
    cupped blades). ``up_axis`` describes the local frame, independent of object
    scale; source indoor flattening is in the object's local Z scale. Optional
    branch_origin is in local coordinates; an external point is projected inside
    the envelope and the actual attachment is returned in metrics.
    """
    minimum, maximum = _point(bounds_min, 'bounds_min'), _point(bounds_max, 'bounds_max')
    if any(b <= a for a, b in zip(minimum, maximum)):
        raise ValueError('Canopy bounds must have positive extent on all three axes')
    if kind not in ('tree', 'indoor'):
        raise ValueError("kind must be 'tree' or 'indoor'")
    if up_axis not in (0, 1, 2) or isinstance(up_axis, bool):
        raise ValueError('up_axis must be 0, 1 or 2')
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError('seed must be an integer for reproducible geometry')
    axes = ((up_axis+1)%3, (up_axis+2)%3, up_axis)
    center = tuple((a+b)*.5 for a, b in zip(minimum, maximum))
    half = tuple((b-a)*.5 for a, b in zip(minimum, maximum))
    origin = (0., 0., -.6)
    clipped = False
    if branch_origin is not None:
        point = _point(branch_origin, 'branch_origin')
        origin = tuple((point[axis]-center[axis])/half[axis] for axis in axes)
        if _length(origin) > .90:
            origin = _mul(_unit(origin), .90)
            clipped = True
    mesh = _empty()
    rng = random.Random(seed)
    (_tree if kind == 'tree' else _indoor)(mesh, origin, rng)
    max_radius = max(_length(p) for p in mesh['vertices'])
    if max_radius > _LIMIT + 1e-8:
        raise RuntimeError(f'Generated botanical geometry exceeds the ellipsoid: {max_radius}')
    def local(p):
        result = list(center)
        for i, axis in enumerate(axes):
            result[axis] += p[i]*half[axis]
        return tuple(result)
    mesh['vertices'] = [local(p) for p in mesh['vertices']]
    for leaf in mesh['leaves']:
        leaf['base'], leaf['tip'] = local(leaf['base']), local(leaf['tip'])
        leaf['length'] = _length(_sub(leaf['tip'], leaf['base']))
    for branch in mesh['branches']:
        branch['points'] = [local(p) for p in branch['points']]
        # Radii were normalized before anisotropic envelope mapping; do not
        # misrepresent these as circular local-space radii after that mapping.
        branch['normalized_radii'] = branch.pop('radii')
    _finish(mesh, kind, seed, minimum, maximum)
    mesh['metrics'].update({'branch_origin': local(origin), 'branch_origin_projected': clipped,
                            'max_normalized_radius': max_radius, 'up_axis': up_axis,
                            'opaque_geometry': True, 'double_sided_leaves_required': True})
    return mesh


def generate_branch(points, radii, *, sides=6):
    """Return one closed tapered branch in caller coordinates for a scaffold.

    Consecutive points must differ and must not reverse by 180 degrees. Radii
    are actual local units here. This helper does not constrain an envelope.
    """
    points = [_point(p, 'branch point') for p in points]
    if len(points) < 2 or len(radii) != len(points):
        raise ValueError('A branch needs at least two points and one radius per point')
    if not isinstance(sides, int) or isinstance(sides, bool) or not 3 <= sides <= 12:
        raise ValueError('Branch sides must be an integer from 3 through 12')
    if not all(math.isfinite(r) and r > 0 for r in radii):
        raise ValueError('Branch radii must be finite and positive')
    for a, b in zip(points, points[1:]):
        _unit(_sub(b, a))
    mesh = _empty()
    _tube(mesh, points, radii, sides)
    return _finish(mesh, 'branch', None)
