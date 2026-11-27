"""Placement and exact triangle/AABB checks for the isolated TV presentation."""
from __future__ import annotations
import math

FRAME_SOURCE_ID = "source.mesh.000531"
SCREEN_SOURCE_ID = "source.mesh.000532"
REPLACED_SOURCE_IDS = (FRAME_SOURCE_ID, SCREEN_SOURCE_ID)
SCALE = 1.70
BOTTOM_FT = 3.0
CENTER_EAST_FT = 16.6
FORWARD_FT = 0.015
CHAIR_ROOT_SOURCE_ID = 'source.group.000503'
CHAIR_SOURCE_IDS = tuple(f'source.mesh.{i:06d}' for i in range(504,514))
TABLE_SOURCE_IDS = ('source.mesh.000514', 'source.mesh.000515')
LAMP_SOURCE_IDS = tuple(f'source.mesh.{i:06d}' for i in range(517,520))
REMOVED_FURNITURE_SOURCE_IDS = ('source.mesh.000502', 'source.mesh.000516')


def chair_back_translation_html(distance=3.0, yaw=.7):
    """Move along the original chair's local -Z without changing its yaw."""
    return (-math.sin(yaw)*distance, 0.0, -math.cos(yaw)*distance)


def furniture_translation_plan_html():
    """Caillou-only seating revision: source-relative translations in feet.

    Screenshot-left is negative HTML X. Retain the prior three-foot backward
    chair move, then shift it and the floor lamp two feet toward the sofa.
    Bring the side table alongside this grouping, clear of the walkway.
    """
    old = chair_back_translation_html()
    return [
        {'rootSourceId': CHAIR_ROOT_SOURCE_ID, 'meshSourceIds': list(CHAIR_SOURCE_IDS),
         'translation_html_ft': [old[0]-2, old[1], old[2]], 'collider_id': 'caillou.armchair'},
        *[{'rootSourceId': sid, 'meshSourceIds': [sid],
           'translation_html_ft': [-2.8, 0., -1.6], 'collider_id': None} for sid in TABLE_SOURCE_IDS],
        *[{'rootSourceId': sid, 'meshSourceIds': [sid],
           'translation_html_ft': [-2., 0., 0.], 'collider_id': None} for sid in LAMP_SOURCE_IDS],
    ]


def enlarge_html(point):
    x, y, z = point
    return (x - FORWARD_FT, BOTTOM_FT + SCALE * (y - BOTTOM_FT),
            CENTER_EAST_FT + SCALE * (z - CENTER_EAST_FT))


def bounds(points):
    points = list(points)
    return {"min": [min(p[i] for p in points) for i in range(3)],
            "max": [max(p[i] for p in points) for i in range(3)]}


def bounds_overlap(a, b, tolerance=0.0):
    return all(a["max"][i] >= b["min"][i] - tolerance and
               b["max"][i] >= a["min"][i] - tolerance for i in range(3))


def triangle_box_overlap(triangle, box, tolerance=1e-9):
    """Separating-axis test; includes triangle containment and face contact."""
    center = [(box["min"][i] + box["max"][i]) / 2 for i in range(3)]
    half = [(box["max"][i] - box["min"][i]) / 2 for i in range(3)]
    vertices = [[p[i] - center[i] for i in range(3)] for p in triangle]
    edges = [[vertices[(j + 1) % 3][i] - vertices[j][i] for i in range(3)] for j in range(3)]
    def cross(a, b):
        return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
    axes = [(1, 0, 0), (0, 1, 0), (0, 0, 1), cross(edges[0], edges[1])]
    axes += [cross(edge, axis) for edge in edges for axis in axes[:3]]
    for axis in axes:
        if sum(v*v for v in axis) < 1e-24:
            continue
        projections = [sum(p[i]*axis[i] for i in range(3)) for p in vertices]
        radius = sum(half[i]*abs(axis[i]) for i in range(3))
        if min(projections) > radius + tolerance or max(projections) < -radius - tolerance:
            return False
    return True
